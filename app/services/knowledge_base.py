import hashlib
import threading
from dataclasses import dataclass

import chromadb
from sentence_transformers import SentenceTransformer

from app.core.config import Settings
from app.models import DocumentInfo, RetrievedChunk
from app.services.documents import TextSection, split_text


@dataclass(frozen=True)
class ChunkRecord:
    text: str
    page: int | None
    chunk_index: int


class KnowledgeBase:
    def __init__(self, settings: Settings):
        self.settings = settings
        settings.chroma_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(settings.chroma_dir))
        self.collection = self.client.get_or_create_collection(
            name=settings.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        self._model: SentenceTransformer | None = None
        self._model_lock = threading.Lock()

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            with self._model_lock:
                if self._model is None:
                    try:
                        # 优先命中本机 Hugging Face 缓存，避免每次启动都等待联网探测。
                        self._model = SentenceTransformer(
                            self.settings.embedding_model, local_files_only=True
                        )
                    except OSError:
                        self._model = SentenceTransformer(self.settings.embedding_model)
        return self._model

    def _embed_passages(self, texts: list[str]) -> list[list[float]]:
        inputs = [f"passage: {text}" for text in texts]
        vectors = self.model.encode(inputs, normalize_embeddings=True)
        return vectors.tolist()

    def _embed_query(self, text: str) -> list[float]:
        vector = self.model.encode(f"query: {text}", normalize_embeddings=True)
        return vector.tolist()

    def add_document(self, filename: str, content: bytes, sections: list[TextSection]) -> DocumentInfo:
        document_id = hashlib.sha256(content).hexdigest()[:16]
        records: list[ChunkRecord] = []
        index = 0
        for section in sections:
            for text in split_text(
                section.text, self.settings.chunk_size, self.settings.chunk_overlap
            ):
                records.append(ChunkRecord(text=text, page=section.page, chunk_index=index))
                index += 1
        if not records:
            raise ValueError("文档中未提取到可入库的文本")

        ids = [f"{document_id}:{record.chunk_index}" for record in records]
        metadatas = [
            {
                "document_id": document_id,
                "source": filename,
                "page": record.page or 0,
                "chunk_index": record.chunk_index,
            }
            for record in records
        ]
        self.collection.upsert(
            ids=ids,
            documents=[record.text for record in records],
            embeddings=self._embed_passages([record.text for record in records]),
            metadatas=metadatas,
        )
        return DocumentInfo(document_id=document_id, filename=filename, chunk_count=len(records))

    def search(self, query: str, top_k: int) -> list[RetrievedChunk]:
        count = self.collection.count()
        if count == 0:
            return []
        result = self.collection.query(
            query_embeddings=[self._embed_query(query)],
            n_results=min(top_k, count),
            include=["documents", "metadatas", "distances"],
        )
        chunks: list[RetrievedChunk] = []
        for text, metadata, distance in zip(
            result["documents"][0], result["metadatas"][0], result["distances"][0]
        ):
            page = int(metadata.get("page", 0)) or None
            chunks.append(
                RetrievedChunk(
                    text=text,
                    source=str(metadata["source"]),
                    page=page,
                    chunk_index=int(metadata["chunk_index"]),
                    score=round(max(0.0, 1.0 - float(distance)), 4),
                )
            )
        return chunks

    def list_documents(self) -> list[DocumentInfo]:
        data = self.collection.get(include=["metadatas"])
        grouped: dict[str, DocumentInfo] = {}
        for metadata in data.get("metadatas") or []:
            doc_id = str(metadata["document_id"])
            if doc_id not in grouped:
                grouped[doc_id] = DocumentInfo(
                    document_id=doc_id, filename=str(metadata["source"]), chunk_count=0
                )
            grouped[doc_id].chunk_count += 1
        return sorted(grouped.values(), key=lambda item: item.filename)

    def delete_document(self, document_id: str) -> None:
        self.collection.delete(where={"document_id": document_id})
