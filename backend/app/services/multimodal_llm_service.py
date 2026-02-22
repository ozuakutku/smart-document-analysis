"""
Multimodal LLM service for table summarization and image description.
Uses OpenAI GPT-4o-mini for both text and vision tasks.
"""
import base64
import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class MultimodalLLMService:
    """Service for multimodal LLM tasks (table summarization, image description)."""
    
    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.openai_chat_model,
            api_key=settings.openai_api_key,
            temperature=0.3,
        )
        
        self.vision_llm = ChatOpenAI(
            model=settings.openai_vision_model,
            api_key=settings.openai_api_key,
            temperature=0.3,
        )
        
        logger.info(f"✅ Multimodal LLM service initialized (chat: {settings.openai_chat_model}, vision: {settings.openai_vision_model})")
    
    def summarize_table(self, table_data: Dict[str, Any], table_id: str) -> str:
        """
        Summarize table data using LLM.
        
        Args:
            table_data: Structured table data (headers, rows)
            table_id: Reference ID for the table
        
        Returns:
            Natural language summary of the table
        """
        try:
            logger.info(f"📊 Summarizing table: {table_id}")
            
            # Convert table to readable format
            table_json = json.dumps(table_data, indent=2, ensure_ascii=False)
            
            system_prompt = """You are a technical document analyst. Your task is to summarize tables from technical documents.

Create a natural language summary that:
1. Describes what data the table contains
2. Highlights key trends, patterns, or relationships
3. Notes any significant peaks, minimums, or comparisons
4. Explains the meaning and context

CRITICAL RULES:
- Do NOT alter or invent numbers
- Do NOT list every single row
- Focus on meaningful insights
- Keep it concise but informative
- Do not use markdown tables in your response"""

            user_prompt = f"""Summarize the following table (ID: {table_id}):

{table_json}

Provide a clear, natural language summary suitable for embedding and retrieval."""

            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]
            
            response = self.llm.invoke(messages)
            summary = response.content.strip()
            
            logger.info(f"✅ Table summary generated ({len(summary)} chars)")
            return summary
            
        except Exception as e:
            logger.error(f"❌ Failed to summarize table {table_id}: {e}")
            # Fallback to basic description
            return f"Table {table_id} with {len(table_data.get('rows', []))} rows"
    
    def describe_image(self, image_path: str, figure_id: str) -> str:
        """
        Describe an image using vision LLM.
        
        Args:
            image_path: Path to the image file
            figure_id: Reference ID for the figure
        
        Returns:
            Natural language description of the image
        """
        try:
            logger.info(f"🖼️ Describing image: {figure_id} at {image_path}")
            
            # Read and encode image
            image_data = self._encode_image(image_path)
            
            system_prompt = """You are analyzing an image from a technical document. Provide a detailed description.

Your description should:
1. Identify the type of visual (diagram, chart, photo, schematic, etc.)
2. Describe what it shows or represents
3. Note any visible trends, relationships, or key features
4. Mention any visible text or labels
5. Explain the purpose or meaning

CRITICAL RULES:
- Do NOT guess specific numeric values unless clearly readable
- Focus on visual information and meaning
- Be technical but clear
- Keep it concise"""

            user_prompt = f"""Describe this image from the document (ID: {figure_id}).

Provide a detailed description suitable for embedding and retrieval."""

            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=[
                    {"type": "text", "text": user_prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_data}"
                        }
                    }
                ])
            ]
            
            response = self.vision_llm.invoke(messages)
            description = response.content.strip()
            
            logger.info(f"✅ Image description generated ({len(description)} chars)")
            return description
            
        except Exception as e:
            logger.error(f"❌ Failed to describe image {figure_id}: {e}")
            # Fallback
            return f"Figure {figure_id}: Image in document"
    
    def _encode_image(self, image_path: str) -> str:
        """Encode image to base64."""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
