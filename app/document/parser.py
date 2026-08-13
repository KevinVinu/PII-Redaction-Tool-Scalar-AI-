import os
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
import docx
from docx.document import Document as DocxDocument
from docx.table import Table, _Cell
from docx.text.paragraph import Paragraph

class DocxRunInfo(BaseModel):
    index: int
    text: str
    bold: Optional[bool] = None
    italic: Optional[bool] = None
    underline: Optional[bool] = None
    font_name: Optional[str] = None
    font_size_pt: Optional[float] = None

class DocxParagraphBlock(BaseModel):
    block_id: str
    block_type: str = "paragraph"  # "paragraph" or "table_cell"
    table_index: Optional[int] = None
    row_index: Optional[int] = None
    col_index: Optional[int] = None
    paragraph_index: int
    text: str
    runs: List[DocxRunInfo] = Field(default_factory=list)

class ParsedDocxStructure(BaseModel):
    document_id: str
    filename: str
    total_paragraphs: int
    total_tables: int
    blocks: List[DocxParagraphBlock] = Field(default_factory=list)
    hyperlink_targets: List[str] = Field(default_factory=list)

class DocxStructureParser:
    """Parses DOCX preserving hierarchical structure, runs, tables, and relationships."""

    def parse(self, file_path: str) -> ParsedDocxStructure:
        """Parse DOCX file into structured blocks with full run metadata."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"DOCX file not found at: {file_path}")

        doc = docx.Document(file_path)
        filename = os.path.basename(file_path)
        document_id = os.path.splitext(filename)[0]

        blocks: List[DocxParagraphBlock] = []
        block_counter = 0

        # Extract main document body paragraphs
        for p_idx, p in enumerate(doc.paragraphs):
            p_text = p.text
            if not p_text.strip():
                continue
            
            runs_info: List[DocxRunInfo] = []
            for r_idx, r in enumerate(p.runs):
                runs_info.append(DocxRunInfo(
                    index=r_idx,
                    text=r.text,
                    bold=r.bold,
                    italic=r.italic,
                    underline=r.underline,
                    font_name=r.font.name if r.font else None,
                    font_size_pt=r.font.size.pt if r.font and r.font.size else None
                ))

            block_counter += 1
            blocks.append(DocxParagraphBlock(
                block_id=f"p_{block_counter:05d}",
                block_type="paragraph",
                paragraph_index=p_idx,
                text=p_text,
                runs=runs_info
            ))

        # Extract table cells
        for t_idx, table in enumerate(doc.tables):
            for r_idx, row in enumerate(table.rows):
                for c_idx, cell in enumerate(row.cells):
                    for cp_idx, cp in enumerate(cell.paragraphs):
                        cp_text = cp.text
                        if not cp_text.strip():
                            continue

                        runs_info = []
                        for r_idx_run, r in enumerate(cp.runs):
                            runs_info.append(DocxRunInfo(
                                index=r_idx_run,
                                text=r.text,
                                bold=r.bold,
                                italic=r.italic,
                                underline=r.underline,
                                font_name=r.font.name if r.font else None,
                                font_size_pt=r.font.size.pt if r.font and r.font.size else None
                            ))

                        block_counter += 1
                        blocks.append(DocxParagraphBlock(
                            block_id=f"t_{t_idx:03d}_r{r_idx}_c{c_idx}_p{cp_idx}",
                            block_type="table_cell",
                            table_index=t_idx,
                            row_index=r_idx,
                            col_index=c_idx,
                            paragraph_index=cp_idx,
                            text=cp_text,
                            runs=runs_info
                        ))

        # Extract hyperlink targets from relationships
        hyperlinks = []
        try:
            rels = doc.part.rels
            for rel in rels.values():
                if "hyperlink" in rel.reltype:
                    hyperlinks.append(rel.target_ref)
        except Exception:
            pass

        return ParsedDocxStructure(
            document_id=document_id,
            filename=filename,
            total_paragraphs=len(doc.paragraphs),
            total_tables=len(doc.tables),
            blocks=blocks,
            hyperlink_targets=hyperlinks
        )
