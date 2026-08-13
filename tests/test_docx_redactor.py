import os
import pytest
import docx
from app.document.redactor import DocxRedactor, replace_text_in_paragraph_runs

def test_paragraph_run_level_split_replacement(tmp_path):
    # Create docx with a paragraph where text is split across 3 runs
    doc = docx.Document()
    p = doc.add_paragraph()
    r1 = p.add_run("Contact person is ")
    r2 = p.add_run("Kushal Sub")
    r3 = p.add_run("bayya Hegde")
    r4 = p.add_run(" for details.")
    
    # Test run replacement across split
    count = replace_text_in_paragraph_runs(p, "Kushal Subbayya Hegde", "Daniel Anderson")
    assert count == 1
    assert "Daniel Anderson" in p.text
    assert "Kushal" not in p.text

def test_docx_table_redaction(tmp_path):
    doc = docx.Document()
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Director"
    table.cell(0, 1).text = "Rakhi Girija Shetty"
    table.cell(1, 0).text = "Email"
    table.cell(1, 1).text = "rakhi@shetty.com"

    test_docx = str(tmp_path / "test_table.docx")
    redacted_docx = str(tmp_path / "test_table_redacted.docx")
    doc.save(test_docx)

    redactor = DocxRedactor()
    stats = redactor.redact_document(
        test_docx,
        redacted_docx,
        {
            "Rakhi Girija Shetty": "Sarah Mitchell",
            "rakhi@shetty.com": "sarah.mitchell@example.com"
        }
    )

    assert stats["table_replacements"] == 2
    red_doc = docx.Document(redacted_docx)
    assert red_doc.tables[0].cell(0, 1).text == "Sarah Mitchell"
    assert red_doc.tables[0].cell(1, 1).text == "sarah.mitchell@example.com"
