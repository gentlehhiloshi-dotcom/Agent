// 留空则走 Next.js 同源代理（/api → RAG:8001 或 Agent:8000）
const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ?? "";

export type ChatMode = "agent" | "rag";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function parseError(res: Response): Promise<string> {
  const contentType = res.headers.get("content-type") ?? "";
  if (contentType.includes("text/html")) {
    return "接口返回了网页而不是 JSON（常见于 ngrok 警告页）。请让对方刷新后重试，或确认你用的是 ngrok 链接而非 localhost。";
  }

  try {
    const body = await res.json();
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) {
      return body.detail.map((item: { msg?: string }) => item.msg).join("; ");
    }
    return JSON.stringify(body);
  } catch {
    return res.statusText || "请求失败";
  }
}

function buildRequestInit(options?: RequestInit): RequestInit {
  const headers = new Headers(options?.headers);
  // ngrok 免费版：跳过浏览器警告页，否则 /api 可能拿不到 JSON
  headers.set("ngrok-skip-browser-warning", "1");

  return {
    ...options,
    headers,
  };
}

const CLIENT_HEALTH_TIMEOUT_MS = 4000;
const CLIENT_LONG_TIMEOUT_MS = 120_000;

async function request<T>(
  path: string,
  options?: RequestInit,
  timeoutMs = CLIENT_HEALTH_TIMEOUT_MS
): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...buildRequestInit(options),
      signal: AbortSignal.timeout(timeoutMs),
    });
  } catch (error) {
    const hint =
      error instanceof Error ? error.message : "网络错误";
    throw new ApiError(
      0,
      `${hint}。请确认 RAG(:8001) 与 Agent(:8000) 已启动，且 Next.js dev 代理配置正确。`
    );
  }

  if (!res.ok) {
    throw new ApiError(res.status, await parseError(res));
  }
  return res.json() as Promise<T>;
}

export function getApiBaseUrl(): string {
  if (API_BASE) return API_BASE;
  if (typeof window !== "undefined") return `${window.location.origin}/api`;
  return "/api";
}

export async function healthCheck(): Promise<{
  status: string;
  chroma_connected?: boolean;
  chroma_error?: string;
}> {
  return request("/api/health");
}

export async function agentHealthCheck(): Promise<{ status: string; service?: string }> {
  return request("/api/agent/health");
}

export async function checkAllBackends(
  mode: ChatMode = "agent"
): Promise<{
  rag: boolean;
  agent: boolean;
}> {
  const rag = await healthCheck()
    .then(
      (r) => r.status === "ok" && r.chroma_connected !== false
    )
    .catch(() => false);

  if (mode !== "agent") {
    return { rag, agent: false };
  }

  const agent = await agentHealthCheck()
    .then((r) => r.status === "ok")
    .catch(() => false);

  return { rag, agent };
}

export interface ChatSourceDto {
  filename: string;
  chunk_index: number;
  text: string;
  score: number;
}

export interface ChatMessageDto {
  id: number;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
}

export interface ChatResponseDto {
  answer: string;
  session_id: string;
  history: ChatMessageDto[];
  sources: ChatSourceDto[];
}

export async function sendChat(
  question: string,
  sessionId?: string | null
): Promise<ChatResponseDto> {
  return request(
    "/api/chat",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        ...(sessionId ? { session_id: sessionId } : {}),
      }),
    },
    CLIENT_LONG_TIMEOUT_MS
  );
}

export interface AgentChatResponseDto {
  answer: string;
  session_id: string;
  tools_used: string[];
}

export async function sendAgentChat(
  question: string,
  sessionId?: string | null,
  persist = true
): Promise<AgentChatResponseDto> {
  return request(
    "/api/agent/chat",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        persist,
        ...(sessionId ? { session_id: sessionId } : {}),
      }),
    },
    CLIENT_LONG_TIMEOUT_MS
  );
}

export interface UploadTaskResponse {
  task_id: string;
}

export interface BatchUploadTaskItem {
  filename: string;
  task_id: string | null;
  status: "queued" | "failed";
  error?: string | null;
}

export interface BatchUploadResponse {
  total: number;
  queued_count: number;
  failed_count: number;
  tasks: BatchUploadTaskItem[];
}

export async function uploadFile(file: File): Promise<UploadTaskResponse> {
  const form = new FormData();
  form.append("file", file);
  return request("/api/upload", { method: "POST", body: form }, CLIENT_LONG_TIMEOUT_MS);
}

export async function uploadBatch(files: File[]): Promise<BatchUploadResponse> {
  const form = new FormData();
  for (const file of files) {
    form.append("files", file);
  }
  return request("/api/upload/batch", { method: "POST", body: form }, CLIENT_LONG_TIMEOUT_MS);
}

export interface TaskStatusDto {
  status: string;
  index_status: string;
  task_id: string;
  filename: string;
  error_message: string | null;
  num_chunks: number;
  created_at: string;
  finished_at: string | null;
}

export interface IndexStatusDto {
  ready: boolean;
  index_status: string;
  pending_tasks: number;
  processing_tasks: number;
  vector_count: number;
  searchable_count?: number;
  index_healthy?: boolean;
  message: string;
}

export async function getIndexStatus(): Promise<IndexStatusDto> {
  return request("/api/index/status");
}

export async function pollIndexUntilReady(
  onProgress?: (status: IndexStatusDto) => void,
  intervalMs = 1500,
  maxAttempts = 40
): Promise<IndexStatusDto> {
  for (let i = 0; i < maxAttempts; i++) {
    const status = await getIndexStatus();
    onProgress?.(status);
    if (status.ready) {
      return status;
    }
    await new Promise((resolve) => setTimeout(resolve, intervalMs));
  }
  throw new ApiError(503, "索引等待超时，请稍后再试");
}

export async function getTaskStatus(taskId: string): Promise<TaskStatusDto> {
  return request(`/api/task/${taskId}`);
}

const TERMINAL_TASK_STATUSES = new Set(["success", "failed"]);

export async function pollTaskUntilDone(
  taskId: string,
  onProgress?: (task: TaskStatusDto) => void,
  intervalMs = 2000
): Promise<TaskStatusDto> {
  for (;;) {
    const task = await getTaskStatus(taskId);
    onProgress?.(task);
    if (TERMINAL_TASK_STATUSES.has(task.status)) {
      return task;
    }
    await new Promise((resolve) => setTimeout(resolve, intervalMs));
  }
}

export interface KnowledgeFileStat {
  filename: string;
  chunk_count: number;
}

export interface KnowledgeStatsDto {
  vector_count: number;
  searchable_count: number;
  index_healthy: boolean;
  files: KnowledgeFileStat[];
}

export async function getKnowledgeStats(): Promise<KnowledgeStatsDto> {
  return request("/api/knowledge/stats");
}

export interface DeleteDocumentResponseDto {
  filename: string;
  deleted_chunks: number;
  remaining_vectors: number;
}

export async function deleteKnowledgeDocument(
  filename: string
): Promise<DeleteDocumentResponseDto> {
  return request(
    `/api/knowledge/documents/${encodeURIComponent(filename)}`,
    { method: "DELETE" }
  );
}

export interface DeleteSessionResponseDto {
  session_id: string;
  deleted_messages: number;
}

export async function deleteChatSession(
  sessionId: string
): Promise<DeleteSessionResponseDto> {
  return request(`/api/sessions/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
  });
}
