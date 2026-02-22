from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

from app.core.config import get_settings


class QdrantManager:
    def __init__(self, embedding_dimension: int = 1536) -> None:
        self.settings = get_settings()
        self.client = self._build_client()
        self.collection_name = self.settings.qdrant_collection
        self.embedding_dimension = embedding_dimension
        self._ensure_collection()

    def _build_client(self) -> QdrantClient:
        if self.settings.qdrant_url:
            return QdrantClient(url=self.settings.qdrant_url, api_key=self.settings.qdrant_api_key)
        return QdrantClient(host=self.settings.qdrant_host, port=self.settings.qdrant_port)

    def _ensure_collection(self) -> None:
        collections = self.client.get_collections().collections
        names = {c.name for c in collections}
        if self.collection_name not in names:
            print(f"📦 Qdrant collection oluşturuluyor: {self.collection_name} (dimension: {self.embedding_dimension})")
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=self.embedding_dimension, distance=Distance.COSINE),
            )

    @staticmethod
    def build_filter(owner_id: int | None = None, document_ids: list[int] | None = None) -> dict | None:
        """
        LangChain QdrantVectorStore için metadata filter dictionary oluştur.
        LangChain metadata dict formatını kullanır (Qdrant Filter objesi DEĞİL!)
        """
        if owner_id is None and not document_ids:
            return None
        
        filter_dict = {}
        
        if owner_id is not None:
            filter_dict["owner_id"] = owner_id
        
        if document_ids:
            # LangChain $in operatörünü destekliyor
            filter_dict["document_id"] = {"$in": document_ids}
        
        return filter_dict

