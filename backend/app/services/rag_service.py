from __future__ import annotations

from typing import Optional
import json
from pathlib import Path

from langchain.schema import Document as LCDocument
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore

from app.core.config import get_settings
from app.models.document import Document
from app.services.document_parser import extract_text
from app.services.vector_service import QdrantManager

# Advanced PDF processing
from app.services.pdf_ingestion_pipeline import PDFIngestionPipeline
from app.services.pdf_models import Block, BlockType, BoundingBox, SemanticChunk
from app.services.block_processors import ImageBlockProcessor
from app.services.multimodal_llm_service import MultimodalLLMService


class RagService:
    def __init__(self) -> None:
        settings = get_settings()
        
        print("🤖 OpenAI kullanılıyor")
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY tanımlı değil")
        
        self.embeddings = OpenAIEmbeddings(
            model=settings.openai_embed_model,
            api_key=settings.openai_api_key,
        )
        self.llm = ChatOpenAI(
            model=settings.openai_chat_model,
            api_key=settings.openai_api_key,
            temperature=0,
        )
        # OpenAI text-embedding-3-small boyutu: 1536
        self.embedding_dimension = 1536
        self.is_gemini = False

        self.splitter = RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=150)
        self.qdrant = QdrantManager(embedding_dimension=self.embedding_dimension)
        self.store = QdrantVectorStore(
            client=self.qdrant.client,
            collection_name=self.qdrant.collection_name,
            embedding=self.embeddings,
        )

    def ingest_document(self, doc: Document, is_admin: bool = False, session_id: Optional[int] = None) -> int:
        text = extract_text(doc.storage_path).strip()
        if not text:
            print(f"⚠️  Belge boş: {doc.filename}")
            return 0

        print(f"📄 Belge işleniyor: {doc.filename} ({len(text)} karakter)")
        chunks = self.splitter.split_text(text)
        
        docs = [
            LCDocument(
                page_content=chunk,
                metadata={
                    "owner_id": int(doc.owner_id),
                    "document_id": int(doc.id),
                    "is_admin": is_admin,
                    "session_id": session_id,
                    "filename": doc.filename,
                },
            )
            for chunk in chunks
        ]
        
        try:
            self.store.add_documents(docs)
            return len(docs)
        except Exception as e:
            print(f"❌ Qdrant kayıt hatası: {e}")
            raise

    def ingest_document_advanced(self, doc: Document, is_admin: bool = False, session_id: Optional[int] = None) -> int:
        """
        Advanced PDF ingestion.
        """
        file_path = doc.storage_path
        
        if not file_path.lower().endswith('.pdf'):
            return self.ingest_document(doc, is_admin, session_id)
        
        try:
            pipeline = PDFIngestionPipeline()
            result = pipeline.ingest(file_path, str(doc.id))
            
            # Convert semantic chunks with is_admin and session_id flags
            lc_docs = self._chunks_to_langchain_docs(result.chunks, doc, is_admin, session_id)
            
            self.store.add_documents(lc_docs)
            self._update_document_metadata(doc, result)
            
            return len(lc_docs)
            
        except Exception as e:
            print(f"❌ Advanced processing failed: {e}")
            return self.ingest_document(doc, is_admin)

    def ingest_image(self, doc: Document, is_admin: bool = False, session_id: Optional[int] = None) -> int:
        """
        Process standalone image upload.
        """
        print(f"🖼️  Processing image: {doc.filename}")
        file_path = doc.storage_path
        
        try:
            llm_service = MultimodalLLMService()
            image_processor = ImageBlockProcessor(llm_service)
            
            block = Block(
                id=f"img_{doc.id}",
                type=BlockType.IMAGE,
                page=1,
                bbox=BoundingBox(0, 0, 1000, 1000, 1000, 1000),
                raw_content="",
                y_position=0,
                confidence=1.0,
                metadata={}
            )
            
            chunk = image_processor.process(block, file_path)
            if not chunk:
                raise ValueError("Görsel işlenemedi")
            
            lc_docs = self._chunks_to_langchain_docs([chunk], doc, is_admin, session_id)
            
            self.store.add_documents(lc_docs)
            doc.processing_method = "image_ocr_vision"
            doc.has_images = 1
            doc.chunk_count = 1
            
            return 1
            
        except Exception as e:
            print(f"❌ Image ingestion failed: {e}")
            raise
    
    def _chunks_to_langchain_docs(
        self,
        chunks: list[SemanticChunk],
        doc: Document,
        is_admin: bool = False,
        session_id: Optional[int] = None
    ) -> list[LCDocument]:
        """Convert semantic chunks to LangChain documents."""
        lc_docs = []
        
        for chunk in chunks:
            metadata = chunk.to_vector_metadata(doc.id, doc.owner_id, is_admin, session_id)
            metadata["filename"] = doc.filename
            
            lc_doc = LCDocument(
                page_content=chunk.content,
                metadata=metadata
            )
            lc_docs.append(lc_doc)
        
        return lc_docs
    
    def _update_document_metadata(self, doc: Document, result) -> None:
        """Update document with processing metadata."""
        doc.processing_method = "advanced_layout"
        doc.has_tables = 1 if result.has_tables else 0
        doc.has_images = 1 if result.has_images else 0
        doc.block_count = result.total_blocks
        doc.processing_metadata = json.dumps({
            "total_pages": result.total_pages,
            "blocks_by_type": result.blocks_by_type,
            "processing_time": result.processing_time,
            "errors": result.errors
        })
        doc.chunk_count = len(result.chunks)

    def answer_question(
        self,
        question: str,
        owner_id: Optional[int] = None,
        document_ids: Optional[list[int]] = None,
        chat_history: Optional[list[dict]] = None,
        session_id: Optional[int] = None,
    ) -> tuple[str, list[str]]:
        print(f"🔍 Soru: {question}")
        print(f"👤 Owner ID: {owner_id} (type: {type(owner_id).__name__ if owner_id else 'None'})")
        print(f"📑 Document IDs: {document_ids}")
        print(f"💬 Session ID: {session_id}")
        
        # FILTER OLMADAN al (LangChain filter uyumsuzluğu nedeniyle)
        print(f"\n🔍 Tüm chunk'ları alıp Python'da filtreleyeceğiz...")
        all_retrieved = self.store.similarity_search(query=question, k=50)  # Daha fazla al
        print(f"📊 Qdrant'tan alınan toplam chunk: {len(all_retrieved)}")
        
        # Python'da filtrele
        filtered = []
        for doc in all_retrieved:
            metadata = doc.metadata
            
            # ✅ DOSYA GÖRÜNÜRLÜK KONTROLÜ
            # 1. Admin belgeleri ise HERKESE AÇIK
            # 2. Değilse sadece sahibi görebilir (ve sadece bu sohbet oturumuna aitse)
            is_authorized = False
            metadata_is_admin = metadata.get("is_admin")
            doc_owner_id = metadata.get("owner_id")
            doc_session_id = metadata.get("session_id")
            
            # Admin kontrolü
            if metadata_is_admin is True or doc_owner_id == 1: # doc_owner_id == 1 is a fallback for admin docs
                is_authorized = True
            # Kullanıcı kontrolü: Sahibi olmalı VE (ya bu oturumda yüklenmiş olmalı ya da oturum bağımsız olmalı)
            elif owner_id and doc_owner_id == owner_id:
                # Document is visible to owner if:
                # 1. It's not tied to any session (doc_session_id is None)
                # 2. OR the current query is not session-specific (session_id is None)
                # 3. OR the document's session_id matches the current session_id
                if doc_session_id is None or session_id is None or doc_session_id == session_id:
                    is_authorized = True
                
            if not is_authorized:
                continue
            
            # Document ID kontrolü (belirli belgeler seçilmişse)
            if document_ids and metadata.get("document_id") not in document_ids:
                continue
            
            filtered.append(doc)
            
            # İlk 6 chunk'ı al
            if len(filtered) >= 6:
                break
        
        print(f"✅ Filtrelenen chunk sayısı: {len(filtered)}")

        if not filtered:
            print("❌ Filtreleme sonrası hiç chunk kalmadı!")
            return "Bu soruyu yanitlamak icin belgelerde yeterli baglam bulunamadi.", []
        
        print(f"✅ {len(filtered)} chunk kullanılacak:")
        for i, doc in enumerate(filtered):
            print(f"  [{i+1}] {doc.metadata.get('filename')} (doc_id: {doc.metadata.get('document_id')}) - {doc.page_content[:100]}...")

        context = "\n\n".join(d.page_content for d in filtered)
        sources = sorted({d.metadata.get("filename", "unknown") for d in filtered})

        prompt_text = f"""
You are a retrieval-grounded AI assistant.
Your task is to answer the user's question using ONLY the provided context.
SADECE TÜRKÇE CEVAP VER.

CRITICAL RULES:
1. Grounding constraint: Use only the provided context. Do NOT use prior knowledge. Do NOT make assumptions.
2. Missing information handling: If the answer is not explicitly present in the context, say: "Sunulan bağlamda bu soruyu yanıtlamak için yeterli bilgi bulunmamaktadır."
3. Hallucination prevention: Do NOT invent facts. Do NOT infer unstated conclusions.
4. Evidence requirement: Every claim must be supported by the context. Cite or quote relevant parts of the context.
5. Accuracy priority: Correctness is more important than completeness.

OUTPUT FORMAT (Çok önemli: Her blok arasında mutlaka iki adet satır başı (empty line) bırakın):
Cevap: <bağlama dayalı Türkçe yanıt>

Delil: <bağlamdan ilgili alıntılar veya referanslar>

Güven: <Yüksek | Orta | Düşük>

---
Context:
{context}

---
Question:
{question}
"""
        
        print(f"💬 LLM'e gönderiliyor...")
        # Gemini için direkt invoke, OpenAI için LangChain chain
        if self.is_gemini:
            answer = self.llm.invoke(prompt_text)
        else:
            prompt = ChatPromptTemplate.from_template(
                """
                Sen belge analiz asistanisin.
                Sadece verilen baglamdaki bilgiye dayanarak cevap ver.
                Baglam yetersizse bunu acikca belirt.

                Soru: {question}

                Baglam:
                {context}
                """
            )
            chain = prompt | self.llm | StrOutputParser()
            answer = chain.invoke({"question": question, "context": context})
        
        print(f"✅ Cevap alındı: {len(answer)} karakter")
        return answer, sources
    
    def answer_question_stream(
        self,
        question: str,
        owner_id: Optional[int] = None,
        document_ids: Optional[list[int]] = None,
        chat_history: Optional[list[dict]] = None,
        session_id: Optional[int] = None,
    ):
        """
        Soru-cevap streaming - Token-by-token yanıt.
        Yields: dict ile {"type": "token"|"sources"|"done", "data": ...}
        """
        print(f"🔍 Streaming Soru: {question}")
        print(f"📜 Chat History: {len(chat_history) if chat_history else 0} mesaj")
        
        # FILTER OLMADAN al
        all_retrieved = self.store.similarity_search(query=question, k=50)
        
        # Python'da filtrele
        filtered = []
        for doc in all_retrieved:
            metadata = doc.metadata
            
            # ✅ DOSYA GÖRÜNÜRLÜK KONTROLÜ
            is_authorized = False
            metadata_is_admin = metadata.get("is_admin")
            doc_owner_id = metadata.get("owner_id")
            doc_session_id = metadata.get("session_id")
            
            if metadata_is_admin is True or doc_owner_id == 1:
                is_authorized = True
            elif owner_id and doc_owner_id == owner_id:
                if doc_session_id is None or doc_session_id == session_id:
                    is_authorized = True
                
            if not is_authorized:
                continue

            if document_ids and metadata.get("document_id") not in document_ids:
                continue
            filtered.append(doc)
            if len(filtered) >= 6:
                break
        
        if not filtered:
            yield {"type": "error", "data": "İlgili chunk bulunamadı"}
            return
        
        # Context oluştur
        context = "\n\n".join([doc.page_content for doc in filtered])
        sources = list(set([doc.metadata.get("filename", "Bilinmeyen") for doc in filtered]))
        
        # Önce kaynakları gönder
        yield {"type": "sources", "data": sources}
        
        # ✅ SİSTEM PROMPTU TANIMI
        system_instruction = """
You are a retrieval-grounded AI assistant.
Your task is to answer the user's question using ONLY the provided context and previous chat history.
SADECE TÜRKÇE CEVAP VER.

CRITICAL RULES:
1. Grounding constraint: Use only the provided context. Do NOT use prior knowledge. Do NOT make assumptions.
2. Missing information handling: If the answer is not explicitly present in the context, say: "Sunulan bağlamda bu soruyu yanıtlamak için yeterli bilgi bulunmamaktadır."
3. Hallucination prevention: Do NOT invent facts. Do NOT infer unstated conclusions.
4. Evidence requirement: Every claim must be supported by the context. Cite or quote relevant parts of the context.
5. Accuracy priority: Correctness is more important than completeness.

OUTPUT FORMAT (Çok önemli: Her blok arasında mutlaka iki adet satır başı (empty line) bırakın):
Cevap: <bağlama dayalı Türkçe yanıt>

Delil: <bağlamdan ilgili alıntılar veya referanslar>

Güven: <Yüksek | Orta | Düşük>
"""
        
        # Importlar
        from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
        from langchain_core.messages import AIMessage, HumanMessage
        if chat_history:
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_instruction + "\n\nContext:\n{context}"),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{question}"),
            ])
            
            # Chat history'yi LangChain formatına çevir
            messages = []
            for msg in chat_history:
                if msg["role"] == "user":
                    messages.append(HumanMessage(content=msg["content"]))
                else:
                    messages.append(AIMessage(content=msg["content"]))
            
            chain = prompt | self.llm
            stream_input = {"question": question, "context": context, "chat_history": messages}
        else:
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_instruction + "\n\nContext:\n{context}"),
                ("human", "{question}"),
            ])
            chain = prompt | self.llm
            stream_input = {"question": question, "context": context}
        
        # Stream token'ları
        for chunk in chain.stream(stream_input):
            # LangChain AIMessage veya string chunk döner
            if hasattr(chunk, 'content'):
                text = chunk.content
            else:
                text = str(chunk)
            
            if text:
                yield {"type": "token", "data": text}
        
        # Bittiğini bildir
        yield {"type": "done", "data": ""}


_rag_service: RagService | None = None


def get_rag_service() -> RagService:
    global _rag_service
    if _rag_service is None:
        _rag_service = RagService()
    return _rag_service
