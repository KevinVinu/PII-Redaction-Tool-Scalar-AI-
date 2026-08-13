import os
import re
from typing import Dict, List, Tuple, Optional, Set
import docx
from docx.text.paragraph import Paragraph
from app.config import logger

def replace_text_in_paragraph_runs(paragraph: Paragraph, search_text: str, replacement_text: str) -> int:
    """
    Replace all occurrences of search_text in a paragraph while preserving formatting
    and handling text split across multiple runs.
    Returns the number of replacements made.
    """
    if not search_text:
        return 0

    if not paragraph.runs:
        if paragraph.text and search_text in paragraph.text:
            paragraph.text = paragraph.text.replace(search_text, replacement_text)
            return 1
        return 0

    full_text = "".join(r.text for r in paragraph.runs)
    if search_text not in full_text:
        # Fallback check on paragraph.text in case runs don't match
        if paragraph.text and search_text in paragraph.text:
            paragraph.text = paragraph.text.replace(search_text, replacement_text)
            return 1
        return 0


    replacements_count = 0

    while search_text in "".join(r.text for r in paragraph.runs):
        runs = paragraph.runs
        run_texts = [r.text for r in runs]
        
        char_to_run_idx = []
        char_to_run_offset = []
        for r_idx, r_text in enumerate(run_texts):
            for offset, ch in enumerate(r_text):
                char_to_run_idx.append(r_idx)
                char_to_run_offset.append(offset)

        full_p_text = "".join(run_texts)
        match_start = full_p_text.find(search_text)
        if match_start == -1:
            break

        match_end = match_start + len(search_text)
        start_run = char_to_run_idx[match_start]
        start_offset = char_to_run_offset[match_start]
        
        end_run = char_to_run_idx[match_end - 1]
        end_offset = char_to_run_offset[match_end - 1]

        if start_run == end_run:
            r = runs[start_run]
            r.text = r.text[:start_offset] + replacement_text + r.text[end_offset + 1:]
        else:
            first_run = runs[start_run]
            first_run.text = first_run.text[:start_offset] + replacement_text

            for mid_idx in range(start_run + 1, end_run):
                runs[mid_idx].text = ""

            last_run = runs[end_run]
            last_run.text = last_run.text[end_offset + 1:]

        replacements_count += 1

    return replacements_count

class DocxRedactor:
    """Production-grade DOCX redactor preserving document structure, runs, tables, and hyperlinks."""

    def redact_document(
        self,
        source_docx_path: str,
        output_docx_path: str,
        replacements: Dict[str, str]  # canonical_value -> fake_value
    ) -> Dict[str, int]:
        """
        Redact DOCX file using authoritative replacement mapping.
        Optimized for 100+ page documents with compiled fast-path regex scanning.
        """
        if not os.path.exists(source_docx_path):
            raise FileNotFoundError(f"Source file not found: {source_docx_path}")

        if not replacements:
            # Nothing to replace, copy file
            import shutil
            shutil.copyfile(source_docx_path, output_docx_path)
            return {
                "paragraph_replacements": 0,
                "table_replacements": 0,
                "hyperlink_replacements": 0,
                "total_replacements": 0
            }

        doc = docx.Document(source_docx_path)
        stats = {
            "paragraph_replacements": 0,
            "table_replacements": 0,
            "hyperlink_replacements": 0,
            "total_replacements": 0
        }

        # Sort replacements by length descending
        sorted_replacements = sorted(
            replacements.items(),
            key=lambda item: len(item[0]),
            reverse=True
        )

        # Build fast-filter regex pattern for quick paragraph triage
        escaped_keys = [re.escape(k) for k, _ in sorted_replacements if len(k.strip()) > 0]
        quick_filter_regex = re.compile("|".join(escaped_keys)) if escaped_keys else None

        # 1. Redact main body paragraphs
        for p in doc.paragraphs:
            p_text = p.text
            if not p_text or (quick_filter_regex and not quick_filter_regex.search(p_text)):
                continue

            for raw_val, fake_val in sorted_replacements:
                if raw_val in p.text:
                    count = replace_text_in_paragraph_runs(p, raw_val, fake_val)
                    stats["paragraph_replacements"] += count
                    stats["total_replacements"] += count

        # 2. Redact table cells (with set deduplication on underlying XML _tc elements)
        processed_cells: Set[Any] = set()
        for table in doc.tables:
          for row in table.rows:
            for cell in row.cells:
              if cell._tc in processed_cells:
                continue
              processed_cells.add(cell._tc)

              for cp in cell.paragraphs:
                cp_text = cp.text
                if not cp_text or (
                    quick_filter_regex and not quick_filter_regex.search(cp_text)
                ):
                  continue

                for raw_val, fake_val in sorted_replacements:
                  if raw_val in cp.text:
                    count = replace_text_in_paragraph_runs(
                        cp, raw_val, fake_val
                    )
                    stats["table_replacements"] += count
                    stats["total_replacements"] += count


        # 3. Redact relationships / hyperlinks / mailto targets
        try:
            for rel_id, rel in doc.part.rels.items():
                if "hyperlink" in rel.reltype:
                    target = rel.target_ref
                    for raw_val, fake_val in sorted_replacements:
                        if raw_val in target:
                            new_target = target.replace(raw_val, fake_val)
                            rel._target = new_target
                            stats["hyperlink_replacements"] += 1
                            stats["total_replacements"] += 1
        except Exception as e:
            logger.debug(f"Hyperlink relationship update note: {e}")

        # Save redacted document
        doc.save(output_docx_path)
        logger.info(f"Redacted DOCX saved to {output_docx_path} with {stats['total_replacements']} total replacements.")
        return stats
