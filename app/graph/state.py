from typing import TypedDict, List, Dict, Any, Optional

class RedactionState(TypedDict):
    document_id: str
    source_file_path: str
    output_file_path: str
    
    current_chunk_index: int
    total_chunks: int
    current_chunk_id: str
    current_chunk_text: str
    
    detected_entities: List[Dict[str, Any]]
    resolved_entities: List[Dict[str, Any]]
    
    identity_mapping: Dict[str, str]  # canonical_value -> fake_value
    
    redaction_operations: List[Dict[str, Any]]
    verification_results: Dict[str, Any]
    
    errors: List[str]
    metrics: Dict[str, Any]
    repair_count: int
    status: str
