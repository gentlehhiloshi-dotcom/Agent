import { NextRequest } from "next/server";

const RAG_BACKEND_URL =
  process.env.RAG_BACKEND_URL?.replace(/\/$/, "") ||
  process.env.BACKEND_URL?.replace(/\/$/, "") ||
  "http://127.0.0.1:8001";

const AGENT_BACKEND_URL =
  process.env.AGENT_BACKEND_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

const PROXY_HEALTH_TIMEOUT_MS = 2500;
const PROXY_LONG_TIMEOUT_MS = 120_000;

if (!process.env.NO_PROXY?.includes("127.0.0.1")) {
  process.env.NO_PROXY = [process.env.NO_PROXY, "127.0.0.1", "localhost"]
    .filter(Boolean)
    .join(",");
}

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

function resolveProxyTimeoutMs(pathSegments: string[], method: string): number {
  const joined = pathSegments.join("/");
  if (method === "GET" && (joined === "health" || joined === "agent/health")) {
    return PROXY_HEALTH_TIMEOUT_MS;
  }
  if (joined === "chat" || joined === "agent/chat") {
    return PROXY_LONG_TIMEOUT_MS;
  }
  if (method !== "GET" && method !== "HEAD") {
    return PROXY_LONG_TIMEOUT_MS;
  }
  return PROXY_HEALTH_TIMEOUT_MS;
}

function backendFetch(
  url: string,
  init: RequestInit,
  timeoutMs: number
): Promise<Response> {
  const headers = new Headers(init.headers);
  headers.set("Connection", "close");

  return fetch(url, {
    ...init,
    headers,
    signal: AbortSignal.timeout(timeoutMs),
    cache: "no-store",
  });
}

function resolveTargetUrl(pathSegments: string[], search: string): string {
  const joined = pathSegments.join("/");

  if (pathSegments[0] === "agent") {
    if (pathSegments[1] === "health") {
      return `${AGENT_BACKEND_URL}/api/health${search}`;
    }
    return `${AGENT_BACKEND_URL}/api/${joined}${search}`;
  }

  return `${RAG_BACKEND_URL}/api/${joined}${search}`;
}

async function proxyRequest(request: NextRequest, pathSegments: string[]) {
  const search = request.nextUrl.search;
  const targetUrl = resolveTargetUrl(pathSegments, search);
  const timeoutMs = resolveProxyTimeoutMs(pathSegments, request.method);

  const headers = new Headers(request.headers);
  headers.delete("host");
  headers.delete("connection");
  headers.set("ngrok-skip-browser-warning", "1");

  const init: RequestInit & { duplex?: "half" } = {
    method: request.method,
    headers,
    redirect: "manual",
  };

  if (request.method !== "GET" && request.method !== "HEAD") {
    init.body = request.body;
    init.duplex = "half";
  }

  try {
    const response = await backendFetch(targetUrl, init, timeoutMs);
    const responseHeaders = new Headers(response.headers);
    responseHeaders.delete("content-encoding");
    responseHeaders.delete("transfer-encoding");

    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers: responseHeaders,
    });
  } catch (error) {
    const detail =
      error instanceof Error ? error.message : "backend unreachable";
    return Response.json(
      { detail: `后端不可达 (${targetUrl}): ${detail}` },
      { status: 503 }
    );
  }
}

type RouteContext = { params: Promise<{ path?: string[] }> };

async function resolvePath(context: RouteContext): Promise<string[]> {
  const { path } = await context.params;
  return path ?? [];
}

export async function GET(request: NextRequest, context: RouteContext) {
  return proxyRequest(request, await resolvePath(context));
}

export async function POST(request: NextRequest, context: RouteContext) {
  return proxyRequest(request, await resolvePath(context));
}

export async function PUT(request: NextRequest, context: RouteContext) {
  return proxyRequest(request, await resolvePath(context));
}

export async function PATCH(request: NextRequest, context: RouteContext) {
  return proxyRequest(request, await resolvePath(context));
}

export async function DELETE(request: NextRequest, context: RouteContext) {
  return proxyRequest(request, await resolvePath(context));
}
