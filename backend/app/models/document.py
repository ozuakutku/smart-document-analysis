from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.session import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(512), nullable=False)
    content_type = Column(String(128), nullable=True)
    storage_path = Column(Text, nullable=False)
    status = Column(String(32), default="uploaded", nullable=False)
    chunk_count = Column(Integer, default=0, nullable=False)
    
    # PDF Advanced Processing Metadata
    processing_method = Column(String(32), default="simple", nullable=False)  # simple, advanced_layout
    has_tables = Column(Integer, default=0, nullable=False)  # Using Integer for SQLite compatibility
    has_images = Column(Integer, default=0, nullable=False)
    block_count = Column(Integer, default=0, nullable=False)
    processing_metadata = Column(Text, nullable=True)  # JSON string
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    owner = relationship("User", back_populates="documents")
