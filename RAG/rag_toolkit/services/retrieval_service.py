"""
混合检索服务。

向量召回 + 文件名 get 补检索 + 关键词加权。
存在性问句（有没有/是否有…资料）优先文件名命中，不依赖 HNSW query。
索引损坏时只读全量扫描兜底，不在 chat 路径 repair。
"""

import logging
import re
from typing import Literal

import rag_toolkit.config.settings as settings
from rag_toolkit.services.embedding_service import EmbeddingService, _chroma_field
from rag_toolkit.types import RetrievedChunk

logger = logging.getLogger("rag.retrieval")

QueryMode = Literal["existence", "topic"]

_TERM_RE = re.compile(r"[\u4e00-\u9fff]{2,}|\w{2,}")
_EXISTENCE_RE = re.compile(
    r"(有没有|是否存在|在不在|有无|是否有|有这个资料|有这个文件|有这份|资料在吗|文件在吗|资料库中是否)"
)
_EXISTENCE_PREFIXES = (
    "资料库中是否有",
    "是否存在",
    "在不在",
    "有无",
    "是否有",
    "有没有这个",
    "有没有这份",
)
_QUESTION_SUFFIXES = (
    "是什么",
    "有哪些",
    "讲了什么",
    "讲了些什么",
    "什么意思",
    "怎么",
    "如何",
    "多少分",
    "多少",
    "吗",
    "呢",
    "都",
    "里有什么",
    "内容是什么",
    "资料库中是否有",
    "资料中有没有",
    "有没有",
    "是否存在",
    "在不在",
    "有无",
    "是否有",
    "有没有这个",
    "有没有这份",
    "问题",
    "回答",
    "总结",
    "需要",
    "注意",
    "这个",
    "那个",
    "一份",
    "文件",
    "资料库",
)
_TERM_STOP = frozenset(
    {
        "什么",
        "怎么",
        "如何",
        "是否",
        "有没有",
        "资料",
        "文件",
        "内容",
        "问题",
        "回答",
        "总结",
        "需要",
        "注意",
        "这个",
        "那个",
        "一份",
        "资料库",
    }
)


class RetrievalService:
    def __init__(self) -> None:
        self._embedding = EmbeddingService()
        self._top_k = settings.RAG_TOP_K
        self._fetch_k = settings.RAG_FETCH_K

    def retrieve(self, question: str, top_k: int | None = None) -> list[RetrievedChunk]:
        question = question.strip()
        if not question:
            return []

        try:
            return self._retrieve_impl(question, top_k)
        finally:
            self._embedding.release_after_read()

    def _retrieve_impl(self, question: str, top_k: int | None = None) -> list[RetrievedChunk]:
        k = top_k or self._top_k
        total = self._embedding.refresh_collection()
        if total == 0:
            logger.warning("向量库为空，无法检索")
            return []

        health = self._embedding.get_index_health()
        query_mode = self._detect_query_mode(question)
        query_vector = self._embedding.embed_query(question)

        if query_mode == "existence":
            matched = self._match_filenames(
                question, self._embedding.list_filenames(), query_mode
            )
            if matched:
                chunks = self._filename_targeted_query(question, query_vector, query_mode)
                if chunks:
                    chunks = self._apply_hybrid_scores(question, chunks, query_mode)
                    result = self._finalize_topk(chunks, k, query_mode)
                    logger.info(
                        "检索完成 mode=existence filename_only（库 %d，HNSW %d，命中文件 %s）：%s",
                        total,
                        health["searchable_count"],
                        matched[:3],
                        [{"file": c.filename, "score": c.score} for c in result],
                    )
                    return result

        use_full_scan = total <= settings.RAG_FULL_SCAN_MAX or not health["healthy"]
        fetch_n = total if use_full_scan else min(total, self._fetch_k)

        if use_full_scan:
            chunks = self._parse_results(
                self._embedding.full_scan_query(query_vector, fetch_n)
            )
        else:
            searchable = health["searchable_count"] or total
            chunks = self._vector_query(query_vector, min(fetch_n, searchable))

        chunks.extend(self._filename_targeted_query(question, query_vector, query_mode))
        chunks = self._dedupe_chunks(chunks)
        chunks = self._apply_hybrid_scores(question, chunks, query_mode)
        result = self._finalize_topk(chunks, k, query_mode)

        if result:
            logger.info(
                "检索完成 mode=%s scan=%s（库 %d，HNSW %d）：%s",
                query_mode,
                "full" if use_full_scan else "hnsw",
                total,
                health["searchable_count"],
                [{"file": c.filename, "score": c.score} for c in result],
            )
        return result

    @staticmethod
    def _detect_query_mode(question: str) -> QueryMode:
        if _EXISTENCE_RE.search(question):
            return "existence"
        stripped = question.rstrip("？?").strip()
        if stripped.endswith("吗") and len(stripped) <= 24:
            for prefix in _EXISTENCE_PREFIXES:
                if prefix in question:
                    return "existence"
        return "topic"

    def _vector_query(self, query_vector: list[float], n_results: int) -> list[RetrievedChunk]:
        results = self._embedding.collection.query(
            query_embeddings=[query_vector],
            n_results=max(1, n_results),
            include=["documents", "metadatas", "distances"],
        )
        return self._parse_results(results)

    def _filename_targeted_query(
        self,
        question: str,
        query_vector: list[float],
        query_mode: QueryMode,
    ) -> list[RetrievedChunk]:
        filenames = self._embedding.list_filenames()
        matched = self._match_filenames(question, filenames, query_mode)
        extra: list[RetrievedChunk] = []
        limit = 8 if query_mode == "existence" else 5

        for filename in matched[:limit]:
            try:
                snapshot = self._embedding.get_chunks_by_filename(filename)
                ids = _chroma_field(snapshot.get("ids"))
                if not ids:
                    continue

                embeddings = _chroma_field(snapshot.get("embeddings"))
                documents = _chroma_field(snapshot.get("documents"))
                metadatas = _chroma_field(snapshot.get("metadatas"))
                scored: list[tuple[float, int]] = []
                for idx, emb in enumerate(embeddings):
                    if emb is None:
                        continue
                    scored.append((self._embedding._cosine_similarity(query_vector, emb), idx))
                scored.sort(key=lambda x: x[0], reverse=True)

                per_file = min(8 if query_mode == "existence" else 6, self._top_k + 2)
                for sim, idx in scored[:per_file]:
                    meta = metadatas[idx] or {}
                    score = round(max(0.0, min(1.0, sim)), 4)
                    extra.append(
                        RetrievedChunk(
                            chunk_id=ids[idx],
                            text=documents[idx] or "",
                            filename=str(meta.get("filename", filename)),
                            chunk_index=int(meta.get("chunk_index", 0)),
                            score=score,
                            filename_hit=True,
                        )
                    )
            except Exception as e:
                logger.warning("文件名补检索失败 %s：%s", filename, e)
        return extra

    @staticmethod
    def _normalize_for_match(text: str) -> str:
        return text.lower()

    def _match_filenames(
        self,
        question: str,
        filenames: list[str],
        query_mode: QueryMode = "topic",
    ) -> list[str]:
        terms = self._extract_terms(question)
        query_norm = self._normalize_for_match(question)
        scored: list[tuple[float, str]] = []

        for filename in filenames:
            name_norm = self._normalize_for_match(filename)
            hits = sum(1 for term in terms if len(term) >= 2 and term in name_norm)
            if hits == 0 and len(query_norm) >= 4:
                if query_norm in name_norm or name_norm in query_norm:
                    hits = 1
            if hits == 0:
                continue
            scored.append((hits / max(len(terms), 1), filename))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [name for _, name in scored]

    @staticmethod
    def _dedupe_chunks(chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
        seen: set[str] = set()
        unique: list[RetrievedChunk] = []
        for chunk in chunks:
            if chunk.chunk_id in seen:
                continue
            seen.add(chunk.chunk_id)
            unique.append(chunk)
        return unique

    @staticmethod
    def _extract_terms(text: str) -> list[str]:
        cleaned = text.strip()
        for prefix in sorted(_EXISTENCE_PREFIXES, key=len, reverse=True):
            if cleaned.startswith(prefix):
                cleaned = cleaned[len(prefix) :].strip()
                break
        for token in (
            "资料库中",
            "这个资料",
            "这个文件",
            "这份资料",
            "这份文件",
            "的资料",
            "资料",
            "文件",
        ):
            cleaned = cleaned.replace(token, "")

        for suffix in sorted(_QUESTION_SUFFIXES, key=len, reverse=True):
            if cleaned.endswith(suffix):
                cleaned = cleaned[: -len(suffix)].strip()
                break

        terms = [t.lower() for t in _TERM_RE.findall(cleaned)]
        if not terms and cleaned:
            terms = [cleaned.lower().rstrip("？?。！!")]
        return [t for t in terms if len(t) >= 2 and t not in _TERM_STOP]

    def _apply_hybrid_scores(
        self,
        question: str,
        chunks: list[RetrievedChunk],
        query_mode: QueryMode,
    ) -> list[RetrievedChunk]:
        terms = self._extract_terms(question)
        fn_boost = settings.RAG_KEYWORD_BOOST_FILENAME
        body_boost = settings.RAG_KEYWORD_BOOST_BODY

        scored: list[RetrievedChunk] = []
        for chunk in chunks:
            bonus = 0.0
            filename = chunk.filename.lower()
            body = chunk.text.lower()
            filename_hit = chunk.filename_hit

            for term in terms:
                if term in filename:
                    bonus += fn_boost
                    filename_hit = True
                if term in body:
                    bonus += body_boost

            if query_mode == "existence" and filename_hit:
                bonus += fn_boost

            score = round(min(1.0, chunk.score + bonus), 4)
            scored.append(
                RetrievedChunk(
                    chunk_id=chunk.chunk_id,
                    text=chunk.text,
                    filename=chunk.filename,
                    chunk_index=chunk.chunk_index,
                    score=score,
                    filename_hit=filename_hit,
                )
            )

        scored.sort(key=lambda c: c.score, reverse=True)
        return scored

    @staticmethod
    def _finalize_topk(
        chunks: list[RetrievedChunk],
        top_k: int,
        query_mode: QueryMode,
    ) -> list[RetrievedChunk]:
        ranked = sorted(chunks, key=lambda c: c.score, reverse=True)
        if query_mode != "existence":
            return ranked[:top_k]

        filename_hits = [c for c in ranked if c.filename_hit]
        if not filename_hits:
            return ranked[:top_k]

        reserve = min(settings.RAG_FILENAME_RESERVE_SLOTS, len(filename_hits), top_k)
        selected: list[RetrievedChunk] = []
        seen: set[str] = set()

        for chunk in filename_hits[:reserve]:
            if chunk.chunk_id in seen:
                continue
            seen.add(chunk.chunk_id)
            selected.append(chunk)

        for chunk in ranked:
            if len(selected) >= top_k:
                break
            if chunk.chunk_id in seen:
                continue
            seen.add(chunk.chunk_id)
            selected.append(chunk)
        return selected

    @staticmethod
    def _parse_results(results: dict) -> list[RetrievedChunk]:
        ids = results.get("ids", [[]])[0]
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        chunks: list[RetrievedChunk] = []
        for chunk_id, doc, meta, dist in zip(ids, documents, metadatas, distances):
            meta = meta or {}
            score = max(0.0, min(1.0, 1.0 - float(dist)))
            chunks.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    text=doc or "",
                    filename=str(meta.get("filename", "unknown")),
                    chunk_index=int(meta.get("chunk_index", 0)),
                    score=round(score, 4),
                )
            )
        return chunks


_service: RetrievalService | None = None


def _get_service() -> RetrievalService:
    global _service
    if _service is None:
        _service = RetrievalService()
    return _service


def retrieve(question: str, top_k: int | None = None) -> list[RetrievedChunk]:
    """检索与问题相关的文档块。"""
    return _get_service().retrieve(question, top_k=top_k)


def format_context(chunks: list[RetrievedChunk]) -> str:
    """将 chunk 格式化为纯文本上下文。"""
    if not chunks:
        return "（无相关资料）"
    parts: list[str] = []
    for i, chunk in enumerate(chunks, start=1):
        parts.append(f"[{i}] {chunk.text}")
    return "\n\n".join(parts)


def format_context_with_sources(chunks: list[RetrievedChunk]) -> str:
    """将 chunk 格式化为带来源信息的上下文（供 Agent 工具返回）。"""
    if not chunks:
        return "未找到与问题相关的知识库资料。"
    parts: list[str] = []
    for i, chunk in enumerate(chunks, start=1):
        hit = "（文件名命中）" if chunk.filename_hit else ""
        parts.append(
            f"[{i}] 来源：{chunk.filename}（块 {chunk.chunk_index}，相关度 {chunk.score}）{hit}\n"
            f"{chunk.text}"
        )
    return "\n\n".join(parts)
