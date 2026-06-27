"""
文本向量化与向量存储服务。

通过 Chroma HttpClient 连接独立 Chroma Server（FastAPI / Celery 共享同一服务进程）。
入库 success 条件：chunk 条数达标且 HNSW 可检索条数 = metadata 条数。
"""

import logging

import chromadb
from chromadb.config import Settings as ChromaSettings

import rag_toolkit.config.settings as settings
from rag_toolkit.services.chunk_service import TextChunk

logger = logging.getLogger("rag.app")


def _chroma_field(value):
    """Chroma 可能返回 list/ndarray，不能用 `value or []`。"""
    if value is None:
        return []
    return value


def _to_float_list(vec) -> list[float]:
    if vec is None:
        return []
    if hasattr(vec, "tolist"):
        return [float(x) for x in vec.tolist()]
    return [float(x) for x in vec]


class OpenAIEmbeddingBackend:
    def __init__(self) -> None:
        if not settings.OPENAI_API_KEY:
            raise ValueError("使用 OpenAI Embedding 时请在 .env 中设置 OPENAI_API_KEY")
        from openai import OpenAI

        self._client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self._model = settings.OPENAI_EMBEDDING_MODEL

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        response = self._client.embeddings.create(input=texts, model=self._model)
        sorted_data = sorted(response.data, key=lambda x: x.index)
        return [item.embedding for item in sorted_data]


class LocalEmbeddingBackend:
    def __init__(self) -> None:
        from sentence_transformers import SentenceTransformer

        logger.info("加载本地 Embedding 模型：%s", settings.LOCAL_EMBEDDING_MODEL)
        self._model = SentenceTransformer(settings.LOCAL_EMBEDDING_MODEL)
        self._batch_size = settings.EMBEDDING_BATCH_SIZE

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors = self._model.encode(
            texts,
            batch_size=self._batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
        )
        return vectors.tolist()


class EmbeddingService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._backend = self._create_backend()
        self._chroma_client = None
        self._collection = None
        self._initialized = True
        logger.info(
            "EmbeddingService 就绪 | chroma=%s",
            settings.CHROMA_SERVER_URL,
        )

    def _create_backend(self):
        if settings.EMBEDDING_PROVIDER == "openai":
            return OpenAIEmbeddingBackend()
        return LocalEmbeddingBackend()

    def _open_chroma(self) -> None:
        try:
            self._chroma_client = chromadb.HttpClient(
                host=settings.CHROMA_HOST,
                port=settings.CHROMA_PORT,
                ssl=settings.CHROMA_SSL,
                settings=ChromaSettings(anonymized_telemetry=False),
            )
            self._chroma_client.heartbeat()
        except Exception as e:
            raise ConnectionError(
                f"无法连接 Chroma Server（{settings.CHROMA_SERVER_URL}）。"
                f"请先运行 scripts/run_chroma_server.bat 或 "
                f"'chroma run --path {settings.CHROMA_PERSIST_DIR} "
                f"--host {settings.CHROMA_HOST} --port {settings.CHROMA_PORT}'"
            ) from e

        self._collection = self._chroma_client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def _close_chroma(self) -> None:
        self._collection = None
        client = self._chroma_client
        self._chroma_client = None
        if client is not None:
            del client

    def _ensure_chroma(self) -> None:
        if self._collection is None or self._chroma_client is None:
            self._open_chroma()

    def release_after_read(self) -> None:
        """HttpClient 为无状态 HTTP；保留接口以兼容 API 层 finally 调用。"""
        return

    def refresh_collection(self) -> int:
        """重新连接 Chroma Server 并返回当前向量条数。"""
        self._close_chroma()
        self._open_chroma()
        count = self._collection.count()
        health = self.get_index_health()
        logger.info(
            "Chroma 已刷新 | server=%s | count=%d | HNSW=%d",
            settings.CHROMA_SERVER_URL,
            count,
            health.get("searchable_count", 0),
        )
        if count > 0 and not health["healthy"]:
            logger.warning(
                "HNSW 滞后 metadata=%d searchable=%d，可 POST /api/admin/repair-chroma",
                health["metadata_count"],
                health["searchable_count"],
            )
        return count

    def get_index_health(self) -> dict:
        self._ensure_chroma()
        metadata_count = self._collection.count()
        if metadata_count == 0:
            return {"healthy": True, "metadata_count": 0, "searchable_count": 0}

        searchable_count = self.probe_searchable_count()
        return {
            "healthy": bool(searchable_count >= metadata_count),
            "metadata_count": metadata_count,
            "searchable_count": searchable_count,
        }

    def probe_searchable_count(self) -> int:
        self._ensure_chroma()
        total = self._collection.count()
        if total == 0:
            return 0
        try:
            probe = self.embed_query("检索索引探针")
            result = self._collection.query(
                query_embeddings=[probe],
                n_results=total,
                include=[],
            )
            ids_batch = (result.get("ids") or [[]])[0]
            return len(_chroma_field(ids_batch))
        except Exception as e:
            logger.warning("HNSW 探针失败：%s", e)
            return 0

    @staticmethod
    def _cosine_similarity(a, b) -> float:
        va = _to_float_list(a)
        vb = _to_float_list(b)
        dot = sum(x * y for x, y in zip(va, vb))
        na = sum(x * x for x in va) ** 0.5
        nb = sum(x * x for x in vb) ** 0.5
        if na == 0 or nb == 0:
            return 0.0
        return dot / (na * nb)

    def _get_all_records(self, include: list[str], where: dict | None = None) -> dict:
        self._ensure_chroma()
        if where:
            return self._collection.get(
                where=where,
                include=include,
                limit=100000,
            )

        total = self._collection.count()
        snapshot = self._collection.get(include=include, limit=max(total, 1))
        got = len(_chroma_field(snapshot.get("ids")))
        if got < total:
            logger.warning("Chroma 全库 get 不完整：count=%d，实际 get=%d", total, got)
        return snapshot

    def _collect_repair_records(
        self,
    ) -> tuple[list[str], list[str], list[dict], list[list[float]]] | None:
        self._ensure_chroma()
        expected = self._collection.count()
        snapshot = self._collection.get(include=["documents", "metadatas"], limit=100000)
        ids = _chroma_field(snapshot.get("ids"))
        documents = _chroma_field(snapshot.get("documents"))
        metadatas = _chroma_field(snapshot.get("metadatas"))

        if not ids or len(ids) != expected:
            logger.error("repair 中止：快照条数 %d != count %d", len(ids), expected)
            return None
        if len(documents) != len(ids) or len(metadatas) != len(ids):
            logger.error("repair 中止：documents/metadatas 与 ids 长度不一致")
            return None

        id_to_emb: dict[str, list[float]] = {}
        batch_size = min(max(settings.EMBEDDING_BATCH_SIZE, 1), 32)
        for i in range(0, len(ids), batch_size):
            batch_ids = ids[i : i + batch_size]
            emb_snap = self._collection.get(ids=batch_ids, include=["embeddings"])
            got_ids = _chroma_field(emb_snap.get("ids"))
            got_emb = _chroma_field(emb_snap.get("embeddings"))
            if len(got_ids) != len(batch_ids):
                logger.error("repair 中止：embedding 批次不完整")
                return None
            for chunk_id, emb in zip(got_ids, got_emb):
                if emb is None:
                    return None
                vec = _to_float_list(emb)
                if not vec:
                    return None
                id_to_emb[str(chunk_id)] = vec

        out_ids, out_docs, out_meta, out_emb = [], [], [], []
        for i, chunk_id in enumerate(ids):
            vec = id_to_emb.get(str(chunk_id))
            if vec is None:
                return None
            out_ids.append(chunk_id)
            out_docs.append(documents[i] or "")
            out_meta.append(metadatas[i] or {})
            out_emb.append(vec)
        return out_ids, out_docs, out_meta, out_emb

    def repair_hnsw_index(self) -> int:
        """在 Chroma Server 上全量重建 collection（保留 embedding 数据）。"""
        records = self._collect_repair_records()
        if not records:
            raise RuntimeError("HNSW 重建中止：快照不完整，未修改向量库")

        ids, documents, metadatas, embeddings = records
        name = settings.CHROMA_COLLECTION_NAME
        try:
            self._chroma_client.delete_collection(name)
        except Exception:
            pass

        self._collection = self._chroma_client.create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )

        batch = settings.EMBEDDING_BATCH_SIZE
        for i in range(0, len(ids), batch):
            end = i + batch
            self._collection.add(
                ids=ids[i:end],
                embeddings=embeddings[i:end],
                documents=documents[i:end],
                metadatas=metadatas[i:end],
            )

        health = self.get_index_health()
        if not health["healthy"]:
            raise RuntimeError(
                f"HNSW 重建后仍不一致 metadata={health['metadata_count']} "
                f"searchable={health['searchable_count']}"
            )
        logger.info(
            "HNSW 重建完成 metadata=%d searchable=%d",
            health["metadata_count"],
            health["searchable_count"],
        )
        return health["metadata_count"]

    def ensure_hnsw_consistent(self) -> bool:
        health = self.get_index_health()
        if health["healthy"]:
            return True
        try:
            self.repair_hnsw_index()
        except Exception as e:
            logger.error("HNSW 重建失败：%s", e)
            return False
        return self.get_index_health()["healthy"]

    def full_scan_query(
        self, query_vector: list[float], n_results: int, where: dict | None = None
    ) -> dict:
        self._ensure_chroma()
        snapshot = self._get_all_records(
            include=["embeddings", "documents", "metadatas"],
            where=where,
        )

        ids = _chroma_field(snapshot.get("ids"))
        documents = _chroma_field(snapshot.get("documents"))
        metadatas = _chroma_field(snapshot.get("metadatas"))
        embeddings = _chroma_field(snapshot.get("embeddings"))

        scored: list[tuple[float, int]] = []
        for idx, emb in enumerate(embeddings):
            if emb is None:
                continue
            scored.append((self._cosine_similarity(query_vector, emb), idx))
        scored.sort(key=lambda x: x[0], reverse=True)

        out_ids, out_docs, out_meta, out_dist = [], [], [], []
        for sim, idx in scored[:n_results]:
            out_ids.append(ids[idx])
            out_docs.append(documents[idx] or "")
            out_meta.append(metadatas[idx] or {})
            out_dist.append(max(0.0, 1.0 - sim))

        return {
            "ids": [out_ids],
            "documents": [out_docs],
            "metadatas": [out_meta],
            "distances": [out_dist],
        }

    def get_chunks_by_filename(self, filename: str) -> dict:
        self._ensure_chroma()
        return self._get_all_records(
            where={"filename": filename},
            include=["embeddings", "documents", "metadatas"],
        )

    def delete_by_filename(self, filename: str) -> int:
        self._ensure_chroma()
        try:
            existing = self._collection.get(where={"filename": filename}, include=[])
            ids = _chroma_field(existing.get("ids"))
            if ids:
                self._collection.delete(ids=ids)
                logger.info("已删除旧向量：%s，%d 条", filename, len(ids))
            return len(ids)
        except Exception as e:
            logger.warning("删除旧向量跳过 %s：%s", filename, e)
            return 0

    def embed_and_store(self, chunks: list[TextChunk], filename: str | None = None) -> int:
        if not chunks:
            return 0

        target = filename or chunks[0].filename
        self._ensure_chroma()
        self.delete_by_filename(target)

        texts = [c.text for c in chunks]
        all_embeddings: list[list[float]] = []
        batch_size = settings.EMBEDDING_BATCH_SIZE

        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            logger.info("向量化批次 %d-%d，共 %d 条", i, i + len(batch), len(batch))
            all_embeddings.extend(self._backend.embed_texts(batch))

        ids = [c.chunk_id for c in chunks]
        metadatas = [
            {
                "filename": c.filename,
                "chunk_index": c.index,
                "char_start": c.char_start,
                "char_end": c.char_end,
            }
            for c in chunks
        ]

        self._collection.add(
            ids=ids,
            embeddings=all_embeddings,
            documents=texts,
            metadatas=metadatas,
        )
        total = self._collection.count()
        logger.info(
            "已写入 ChromaDB %d 条 | 文件=%s | 库总量=%d | server=%s",
            len(ids),
            target,
            total,
            settings.CHROMA_SERVER_URL,
        )

        result = self._collection.get(
            where={"filename": target},
            include=[],
            limit=100000,
        )
        file_count = len(_chroma_field(result.get("ids")))
        if file_count < len(chunks):
            raise RuntimeError(
                f"索引验收失败：{target}，期望 {len(chunks)} 块，实际 {file_count} 块"
            )

        health = self.get_index_health()
        if not health["healthy"]:
            if not self.ensure_hnsw_consistent():
                raise RuntimeError(
                    f"索引验收失败：{target}，HNSW metadata={health['metadata_count']} "
                    f"searchable={health['searchable_count']}"
                )
            health = self.get_index_health()

        logger.info(
            "入库成功 %s %d 块 | HNSW %d/%d",
            target,
            len(chunks),
            health["searchable_count"],
            health["metadata_count"],
        )
        return len(ids)

    def verify_document_indexed(self, filename: str, expected_chunks: int) -> bool:
        try:
            self._ensure_chroma()
            result = self._collection.get(
                where={"filename": filename},
                include=[],
                limit=100000,
            )
            file_count = len(_chroma_field(result.get("ids")))
            if file_count < expected_chunks:
                logger.warning(
                    "文件 chunk 不足：%s，期望 %d，实际 %d",
                    filename,
                    expected_chunks,
                    file_count,
                )
                return False

            health = self.get_index_health()
            if not health["healthy"]:
                logger.warning(
                    "HNSW 不完整：metadata=%d，可检索=%d",
                    health["metadata_count"],
                    health["searchable_count"],
                )
                return False

            logger.info(
                "索引验收 OK：%s %d 块，HNSW %d/%d",
                filename,
                expected_chunks,
                health["searchable_count"],
                health["metadata_count"],
            )
            return True
        except Exception as e:
            logger.warning("索引校验异常 %s：%s", filename, e)
            return False

    def embed_query(self, text: str) -> list[float]:
        return self._backend.embed_texts([text])[0]

    @property
    def collection(self):
        self._ensure_chroma()
        return self._collection

    def count_documents(self) -> int:
        self._ensure_chroma()
        return self._collection.count()

    def list_filenames(self) -> list[str]:
        self._ensure_chroma()
        result = self._collection.get(include=["metadatas"], limit=100000)
        names: set[str] = set()
        for meta in _chroma_field(result.get("metadatas")):
            if meta and meta.get("filename"):
                names.add(str(meta["filename"]))
        return sorted(names)

    def list_file_stats(self) -> list[dict]:
        self._ensure_chroma()
        result = self._collection.get(include=["metadatas"], limit=100000)
        counts: dict[str, int] = {}
        for meta in _chroma_field(result.get("metadatas")):
            if meta and meta.get("filename"):
                fn = str(meta["filename"])
                counts[fn] = counts.get(fn, 0) + 1
        return [
            {"filename": fn, "chunk_count": n}
            for fn, n in sorted(counts.items(), key=lambda x: (-x[1], x[0]))
        ]

    def delete_document_vectors(self, filename: str) -> int:
        self.refresh_collection()
        deleted = self.delete_by_filename(filename)
        remaining = self.refresh_collection()
        logger.info("已删除 %s 的 %d 条向量，库剩余 %d 条", filename, deleted, remaining)
        return deleted

    def rebuild_storage(self) -> int:
        """清空 Chroma Server 上的 collection（数据由 Server 持久化到 CHROMA_PERSIST_DIR）。"""
        logger.warning(
            "清空 Chroma collection：%s @ %s",
            settings.CHROMA_COLLECTION_NAME,
            settings.CHROMA_SERVER_URL,
        )
        self._ensure_chroma()
        try:
            self._chroma_client.delete_collection(settings.CHROMA_COLLECTION_NAME)
        except Exception:
            pass
        self._collection = self._chroma_client.create_collection(
            name=settings.CHROMA_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        return self._collection.count()