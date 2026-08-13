from typing import List, Dict, Any
from pydantic import BaseModel, Field
from app.config import settings
from app.document.parser import ParsedDocxStructure, DocxParagraphBlock

class DocumentChunk(BaseModel):
    document_id: str
    chunk_id: str
    page_or_section: str
    text: str
    source_order: int
    block_ids: List[str] = Field(default_factory=list)
    char_count: int = 0

class IntelligentChunker:
    """Paragraph and table-aware document chunker maintaining contextual coherence."""

    def __init__(self, target_chunk_size: int = 3000, overlap_size: int = 200):
        self.target_chunk_size = target_chunk_size
        self.overlap_size = overlap_size

    def chunk_document(self, parsed_doc: ParsedDocxStructure) -> List[DocumentChunk]:
        """Convert parsed document blocks into context-aware chunks."""
        chunks: List[DocumentChunk] = []
        current_blocks: List[DocxParagraphBlock] = []
        current_text_parts: List[str] = []
        current_char_len = 0
        chunk_counter = 0

        for block in parsed_doc.blocks:
            block_text = block.text.strip()
            if not block_text:
                continue

            block_len = len(block_text) + 2  # Including newline separator

            # If adding this block exceeds target chunk size and we already have content
            if current_char_len + block_len > self.target_chunk_size and current_blocks:
                chunk_counter += 1
                combined_text = "\n\n".join(current_text_parts)
                section_label = f"Section_{(chunk_counter - 1) // 5 + 1}"
                
                chunks.append(DocumentChunk(
                    document_id=parsed_doc.document_id,
                    chunk_id=f"chunk_{chunk_counter:04d}",
                    page_or_section=section_label,
                    text=combined_text,
                    source_order=chunk_counter,
                    block_ids=[b.block_id for b in current_blocks],
                    char_count=len(combined_text)
                ))

                # Reset
                current_blocks = [block]
                current_text_parts = [block_text]
                current_char_len = block_len
            else:
                current_blocks.append(block)
                current_text_parts.append(block_text)
                current_char_len += block_len

        # Flush remaining blocks
        if current_blocks:
            chunk_counter += 1
            combined_text = "\n\n".join(current_text_parts)
            section_label = f"Section_{(chunk_counter - 1) // 5 + 1}"
            chunks.append(DocumentChunk(
                document_id=parsed_doc.document_id,
                chunk_id=f"chunk_{chunk_counter:04d}",
                page_or_section=section_label,
                text=combined_text,
                source_order=chunk_counter,
                block_ids=[b.block_id for b in current_blocks],
                char_count=len(combined_text)
            ))

        return chunks
