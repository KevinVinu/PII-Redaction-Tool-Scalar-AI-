import os
import pytest
import docx
from app.graph.workflow import create_redaction_graph

def test_full_pipeline_integration(tmp_path):
    # Create a realistic test document
    doc = docx.Document()
    doc.add_heading("Red Herring Prospectus Excerpt", level=1)
    
    p1 = doc.add_paragraph("The Key Managerial Personnel is Kushal Subbayya Hegde, reachable at ksh.ipo@nuvama.com.")
    p2 = doc.add_paragraph("Mr. Hegde has confirmed compliance under PAN ABCDE1234F.")
    p3 = doc.add_paragraph("Telephone number: +91 9876543210. Issue size is ₹7,100 million as of March 31, 2025.")
    
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Signatory"
    table.cell(0, 1).text = "Rakhi Girija Shetty"
    table.cell(1, 0).text = "Credit Card Test"
    table.cell(1, 1).text = "4242 4242 4242 4242"


    test_input = str(tmp_path / "integration_input.docx")
    test_output = str(tmp_path / "integration_output.docx")
    doc.save(test_input)

    # Initialize and run LangGraph workflow
    graph = create_redaction_graph()
    initial_state = {
        "document_id": "integration_test",
        "source_file_path": test_input,
        "output_file_path": test_output,
        "current_chunk_index": 0,
        "total_chunks": 0,
        "current_chunk_id": "",
        "current_chunk_text": "",
        "detected_entities": [],
        "resolved_entities": [],
        "identity_mapping": {},
        "redaction_operations": [],
        "verification_results": {},
        "errors": [],
        "metrics": {},
        "repair_count": 0,
        "status": "initialized"
    }

    final_state = graph.invoke(initial_state)

    # Assertions
    assert os.path.exists(test_output)
    assert final_state["verification_results"]["passed"] is True
    
    red_doc = docx.Document(test_output)
    full_text = "\n".join([p.text for p in red_doc.paragraphs])
    for t in red_doc.tables:
        for row in t.rows:
            for cell in row.cells:
                full_text += "\n" + cell.text

    # Verify structured PII has been redacted
    assert "ksh.ipo@nuvama.com" not in full_text
    assert "ABCDE1234F" not in full_text
    assert "+91 9876543210" not in full_text
    assert "4242 4242 4242 4242" not in full_text
    # Verify non-PII financial and date amounts were preserved

    assert "₹7,100 million" in full_text
    assert "March 31, 2025" in full_text
