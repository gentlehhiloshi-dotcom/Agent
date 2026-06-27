import os
import uuid
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from rag_toolkit.core.logging_config import get_logger

from rag_toolkit.config.settings import (
    UPLOAD_DIR,
    MAX_FILE_SIZE,
    MAX_BATCH_FILES,
    ALLOWED_CONTENT_TYPES,
    ALLOWED_EXTENSIONS,
    CHROMA_SERVER_URL,
)
from rag_toolkit.services.chunk_service import ChunkService
from rag_toolkit.services.embedding_service import EmbeddingService
# 【阶段三新增】RAG 检索、Prompt 组装、LLM 调用
from rag_toolkit.services.retrieval_service import RetrievalService
from rag_toolkit.services.prompt_service import PromptService
from rag_toolkit.services.llm_service import LLMService
from rag_toolkit.services.chat_history_service import ChatHistoryService
from rag_toolkit.services.memory_service import MemoryService
from rag_toolkit.database.connection import get_db
from rag_toolkit.models.chat_model import ChatMessageRead
from rag_toolkit.models.file_task_model import (
    UploadTaskResponse,
    TaskStatusResponse,
    BatchUploadTaskResponse,
    BatchUploadTaskItem,
)
from rag_toolkit.services.status_service import StatusService
from rag_toolkit.services.index_service import IndexService
from rag_toolkit.tasks.ingest_tasks import process_ingest_task
from rag_toolkit.utils.file_utils import (
    generate_unique_filename,
    get_file_extension,
    ensure_dir,
)
from rag_toolkit.retrieval import format_context_with_sources, retrieve
from rag_toolkit.schemas import ChunkSchema, RetrieveRequest, RetrieveResponse

logger = get_logger("app")
upload_logger = get_logger("upload")

router = APIRouter(prefix="/api")

_chunk_service = ChunkService()
_embedding_service = EmbeddingService()

_retrieval_service = RetrievalService()
_prompt_service = PromptService()
_chat_history_service = ChatHistoryService()
_memory_service = MemoryService()
_status_service = StatusService()
_index_service = IndexService()
_llm_service: LLMService | None = None


def _get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service


# ---------- 请求/响应模型 ----------


class IngestRequest(BaseModel):
    filename: str = Field(..., min_length=1, description="源文件名")
    content: str = Field(..., description="文档正文")


class IngestResponse(BaseModel):
    status: str
    num_chunks: int = Field(..., ge=0)


class ChatRequest(BaseModel):
    """【阶段四】多轮对话请求。"""

    session_id: str | None = Field(
        None,
        max_length=64,
        description="会话 ID，同一 ID 共享上下文；不传则自动生成新会话",
    )
    question: str = Field(..., min_length=1, description="用户问题")


class SourceItem(BaseModel):
    filename: str
    chunk_index: int
    text: str
    score: float


class ChatResponse(BaseModel):
    """【阶段四】多轮对话响应。"""

    answer: str = Field(..., description="AI 回答")
    history: list[ChatMessageRead] = Field(
        default_factory=list,
        description="当前会话聊天记录（含本轮）",
    )
    # 兼容旧版前端 / Swagger 测试，仍返回检索来源
    sources: list[SourceItem] = Field(default_factory=list)
    session_id: str | None = Field(None, description="会话 ID（便于客户端续聊）")


# ---------- 内部工具函数 ----------


def _validate_upload(file: UploadFile, file_data: bytes) -> str:
    """校验上传文件，返回小写扩展名；不合法则抛 HTTPException。"""
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型：{file.content_type}，请上传 PDF / DOCX / TXT",
        )
    ext = get_file_extension(file.filename or "")
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件扩展名：{ext}，请上传 .pdf / .docx / .txt",
        )
    if len(file_data) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"文件超过 {MAX_FILE_SIZE // 1024 // 1024}MB 限制",
        )
    return ext


def _ingest_text(filename: str, content: str) -> int:
    """切分并向量化入库，返回 chunk 数量。"""
    chunks = _chunk_service.chunk_document(content=content, filename=filename)
    if not chunks:
        raise ValueError("文档切分后无有效文本块")
    num = _embedding_service.embed_and_store(chunks, filename=filename)
    if not _index_service.verify_task_indexed(filename, num):
        raise HTTPException(status_code=500, detail="向量索引写入或 HNSW 验收失败，请重试")
    return num


async def _save_uploaded_file(file: UploadFile) -> tuple[str, str, str]:
    """
    校验并保存上传文件到磁盘（阶段五：解析入库交给 Celery）。

    Returns:
        (original_filename, saved_as, extension)
    """
    file_data = await file.read()
    ext = _validate_upload(file, file_data)

    ensure_dir(UPLOAD_DIR)
    original_filename = file.filename or "upload"
    unique_filename = generate_unique_filename(original_filename)
    file_path = os.path.join(UPLOAD_DIR, unique_filename)

    with open(file_path, "wb") as f:
        f.write(file_data)
    upload_logger.info(
        "文件已保存 original=%s saved_as=%s size=%d bytes",
        original_filename,
        unique_filename,
        len(file_data),
    )

    return original_filename, file_path, ext


def _is_upload_file(obj) -> bool:
    """兼容 FastAPI / Starlette 的 UploadFile 判断（避免 isinstance 失效）。"""
    return (
        obj is not None
        and not isinstance(obj, (str, bytes))
        and hasattr(obj, "read")
        and hasattr(obj, "filename")
    )


async def _collect_upload_files(request: Request) -> list[UploadFile]:
    """
    从 multipart 表单收集有效文件。

    兼容：files / files[0] / files[1] 等 Swagger 常见字段名；跳过 undefined、空行。
    """
    form = await request.form()
    valid: list[UploadFile] = []
    seen: set[int] = set()

    def try_add(item) -> None:
        if not _is_upload_file(item):
            return
        oid = id(item)
        if oid in seen:
            return
        name = str(item.filename or "").strip()
        if not name or name.lower() in ("undefined", "string"):
            return
        seen.add(oid)
        valid.append(item)  # type: ignore[arg-type]

    for item in form.getlist("files"):
        try_add(item)

    for key, value in form.multi_items():
        if key == "files" or key.startswith("files[") or key.startswith("files."):
            try_add(value)

    if not valid:
        logger.warning(
            "批量上传未解析到文件，表单字段名：%s",
            sorted({k for k, _ in form.multi_items()}),
        )
    return valid


def _enqueue_ingest_task(
    db: Session,
    original_filename: str,
    file_path: str,
    ext: str,
) -> str:
    """创建 pending 任务并投递 Celery，返回 task_id。"""
    task = _status_service.create_task(db, original_filename, file_path)
    process_ingest_task.delay(
        task.task_id,
        file_path,
        original_filename,
        ext,
    )
    upload_logger.info("异步入库任务已入队 task_id=%s file=%s", task.task_id, original_filename)
    return task.task_id


# ---------- 阶段五：异步入库上传 ----------


@router.post(
    "/upload",
    summary="上传文档并创建异步入库任务（阶段五）",
    response_model=UploadTaskResponse,
)
async def upload_document(
    file: UploadFile = File(..., description="支持 PDF / DOCX / PPTX / 图片 / TXT"),
    db: Session = Depends(get_db),
):
    """
    上传文件 → 创建 file_tasks 记录 → 投递 Redis/Celery 队列 → 立即返回 task_id。

    使用 GET /api/task/{task_id} 轮询 pending / processing / success / failed。
    """
    try:
        original_filename, file_path, ext = await _save_uploaded_file(file)
        task_id = _enqueue_ingest_task(db, original_filename, file_path, ext)
        return UploadTaskResponse(task_id=task_id)

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("创建上传任务失败")
        raise HTTPException(status_code=500, detail=f"创建任务失败：{e}") from e


@router.get(
    "/task/{task_id}",
    summary="查询文件入库任务状态",
    response_model=TaskStatusResponse,
)
async def get_task_status(task_id: str, db: Session = Depends(get_db)):
    """查询异步任务状态：pending / processing / success / failed。"""
    task = _status_service.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"任务不存在：{task_id}")

    return TaskStatusResponse(
        status=task.status,
        task_id=task.task_id,
        filename=task.filename,
        error_message=task.error_message,
        num_chunks=task.num_chunks,
        created_at=task.created_at,
        finished_at=task.finished_at,
    )


@router.post(
    "/upload/batch",
    summary="批量上传并创建异步入库任务（阶段五）",
    response_model=BatchUploadTaskResponse,
    openapi_extra={
        "requestBody": {
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "files": {
                                "type": "array",
                                "items": {"type": "string", "format": "binary"},
                                "description": "多个文件，字段名均为 files",
                            }
                        },
                        "required": ["files"],
                    }
                }
            }
        }
    },
)
async def upload_documents_batch(
    request: Request,
    db: Session = Depends(get_db),
):
    """
    一次上传多个文件：每个文件单独创建 task_id 并投递 Redis 队列，由 Worker 并行/排队处理。

    multipart 字段名均为 **files**（可重复多次）。
    Swagger 测试时：只保留已选文件的行，删除「未选择文件」的空行，否则会 422。
    """
    files = await _collect_upload_files(request)
    if not files:
        raise HTTPException(
            status_code=400,
            detail="请至少上传一个有效文件；Swagger 请删除未选文件的空行后再执行",
        )
    if len(files) > MAX_BATCH_FILES:
        raise HTTPException(
            status_code=400,
            detail=f"单次最多上传 {MAX_BATCH_FILES} 个文件",
        )

    tasks: list[BatchUploadTaskItem] = []
    queued_count = 0
    failed_count = 0

    for file in files:
        display_name = file.filename or "unknown"
        item = BatchUploadTaskItem(filename=display_name, status="failed")
        try:
            original_filename, file_path, ext = await _save_uploaded_file(file)
            task_id = _enqueue_ingest_task(db, original_filename, file_path, ext)
            item.filename = original_filename
            item.task_id = task_id
            item.status = "queued"
            queued_count += 1
        except HTTPException as e:
            item.error = str(e.detail)
            failed_count += 1
        except Exception as e:
            item.error = str(e)
            failed_count += 1

        tasks.append(item)

    return BatchUploadTaskResponse(
        total=len(files),
        queued_count=queued_count,
        failed_count=failed_count,
        tasks=tasks,
    )


# ---------- 阶段二：手动 ingest（仍保留，供外部文本入库） ----------


@router.post("/ingest", summary="文档切分并向量化入库", response_model=IngestResponse)
async def ingest_document(body: IngestRequest):
    """
    直接传入纯文本进行切分入库（无需先 upload）。

    若已使用带 `auto_ingest=true` 的 upload，通常无需再调本接口。
    """
    filename = body.filename.strip()
    content = body.content

    if not filename:
        raise HTTPException(status_code=400, detail="filename 不能为空")
    if not content or not content.strip():
        raise HTTPException(status_code=400, detail="content 不能为空")

    try:
        num_stored = _ingest_text(filename, content)
        return IngestResponse(status="success", num_chunks=num_stored)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("文档摄入失败：%s", filename)
        raise HTTPException(status_code=500, detail=f"摄入失败：{e}")


# ---------- 阶段三 + 四：RAG 问答（多轮记忆 + MySQL 持久化） ----------


class IndexStatusResponse(BaseModel):
    ready: bool
    index_status: str
    pending_tasks: int
    processing_tasks: int
    vector_count: int
    searchable_count: int
    index_healthy: bool
    message: str


class KnowledgeStatsResponse(BaseModel):
    vector_count: int
    searchable_count: int
    index_healthy: bool
    files: list[dict]


class DeleteDocumentResponse(BaseModel):
    filename: str
    deleted_chunks: int
    remaining_vectors: int


class AdminActionResponse(BaseModel):
    status: str
    vector_count: int
    message: str


class DeleteSessionResponse(BaseModel):
    session_id: str
    deleted_messages: int


@router.get("/index/status", summary="向量索引就绪状态", response_model=IndexStatusResponse)
async def get_index_status(db: Session = Depends(get_db)):
    """上传后轮询；index_status: pending | indexing | ready | empty | degraded"""
    return IndexStatusResponse(**_index_service.get_status(db))


@router.get("/knowledge/stats", summary="向量库统计", response_model=KnowledgeStatsResponse)
async def get_knowledge_stats():
    """查看向量总数、各文件 chunk 数、HNSW 健康状态。"""
    _embedding_service.refresh_collection()
    health = _embedding_service.get_index_health()
    return KnowledgeStatsResponse(
        vector_count=health["metadata_count"],
        searchable_count=health["searchable_count"],
        index_healthy=health["healthy"],
        files=_embedding_service.list_file_stats(),
    )


@router.delete(
    "/knowledge/documents/{filename}",
    summary="按文件名删除向量",
    response_model=DeleteDocumentResponse,
)
async def delete_knowledge_document(filename: str):
    """从 Chroma 删除指定文件的全部 chunk（不删 uploads 磁盘文件）。"""
    filename = filename.strip()
    if not filename:
        raise HTTPException(status_code=400, detail="filename 不能为空")

    deleted = _embedding_service.delete_document_vectors(filename)
    remaining = _embedding_service.count_documents()
    return DeleteDocumentResponse(
        filename=filename,
        deleted_chunks=deleted,
        remaining_vectors=remaining,
    )


@router.post("/admin/repair-chroma", summary="重建 HNSW 索引（不删数据）", response_model=AdminActionResponse)
async def repair_chroma_index():
    """从已有 embedding 重建 HNSW，修复 metadata 与可检索条数不一致。"""
    try:
        _embedding_service.refresh_collection()
        rebuilt = _embedding_service.repair_hnsw_index()
        health = _embedding_service.get_index_health()
        return AdminActionResponse(
            status="ok" if health["healthy"] else "degraded",
            vector_count=health["metadata_count"],
            message=(
                f"已重建 HNSW，metadata={health['metadata_count']}，"
                f"可检索={health['searchable_count']}"
            ),
        )
    except Exception as e:
        logger.exception("重建 HNSW 失败")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/admin/reset-chroma", summary="清空向量库", response_model=AdminActionResponse)
async def reset_chroma_storage():
    """清空 data/chroma，需重新上传文档。"""
    try:
        total = _embedding_service.rebuild_storage()
        return AdminActionResponse(
            status="ok",
            vector_count=total,
            message="向量库已清空，请重新上传文档",
        )
    except Exception as e:
        logger.exception("清空向量库失败")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post(
    "/retrieve",
    summary="知识库检索（Agent HTTP 边界）",
    response_model=RetrieveResponse,
)
async def rag_retrieve(body: RetrieveRequest) -> RetrieveResponse:
    """混合检索，返回结构化 chunks 与 Agent 可用的 formatted 文本。"""
    query = body.query.strip()
    chunks = retrieve(query, top_k=body.top_k)
    formatted = format_context_with_sources(chunks)
    return RetrieveResponse(
        query=query,
        count=len(chunks),
        chunks=[ChunkSchema.from_chunk(c) for c in chunks],
        formatted=formatted,
    )


@router.post("/chat", summary="RAG 多轮检索问答", response_model=ChatResponse)
async def chat(body: ChatRequest, db: Session = Depends(get_db)):
    """
    完整流程（阶段四）：

    用户提问 → 保存用户消息 → 查询历史 → 拼接上下文 → RAG → 保存 AI 回复 → 返回 history
    """
    question = body.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="question 不能为空")

    session_id = (body.session_id or "").strip() or str(uuid.uuid4())

    try:
        _index_service.assert_ready_for_query(db)

        # 1. 保存用户消息
        _chat_history_service.save_message(db, session_id, "user", question)

        # 2. 查询最近 N 轮历史（含刚保存的用户消息）
        recent = _chat_history_service.get_recent_messages(
            db,
            session_id,
            limit=_memory_service.get_memory_limit(),
        )

        # 3. 拼接多轮上下文
        history_context = _memory_service.build_history_context(recent, question)

        # 4. RAG 检索 + Prompt + LLM
        chunks = _retrieval_service.retrieve(question)
        if not chunks:
            raise HTTPException(status_code=404, detail="未检索到相关内容，请补充知识库后重试")

        prompt = _prompt_service.build_rag_prompt(
            question, chunks, history_context=history_context
        )
        answer = _get_llm_service().generate_answer(prompt)

        # 5. 保存 AI 回复
        _chat_history_service.save_message(db, session_id, "assistant", answer)

        # 6. 返回会话历史（含本轮问答）
        history = _chat_history_service.get_session_history(db, session_id)

        sources = [
            SourceItem(
                filename=c.filename,
                chunk_index=c.chunk_index,
                text=c.text,
                score=c.score,
            )
            for c in chunks
        ]

        return ChatResponse(
            answer=answer,
            history=history,
            sources=sources,
            session_id=session_id,
        )

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("RAG 问答失败")
        raise HTTPException(status_code=500, detail=f"问答失败：{e}")


@router.delete(
    "/sessions/{session_id}",
    summary="删除聊天会话",
    response_model=DeleteSessionResponse,
)
async def delete_chat_session(session_id: str, db: Session = Depends(get_db)):
    """删除 MySQL 中该 session_id 的全部聊天记录。"""
    session_id = session_id.strip()
    if not session_id:
        raise HTTPException(status_code=400, detail="session_id 不能为空")

    deleted = _chat_history_service.delete_session(db, session_id)
    return DeleteSessionResponse(session_id=session_id, deleted_messages=deleted)


@router.get("/health", summary="健康检查")
async def health_check():
    chroma_ok = False
    chroma_error = None
    try:
        _embedding_service.refresh_collection()
        chroma_ok = True
    except Exception as e:
        chroma_error = str(e)
    payload = {
        "status": "ok" if chroma_ok else "degraded",
        "chroma_server": CHROMA_SERVER_URL,
        "chroma_connected": chroma_ok,
    }
    if chroma_error:
        payload["chroma_error"] = chroma_error
    return JSONResponse(payload)
