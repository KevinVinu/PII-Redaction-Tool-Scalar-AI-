import os
import time
from typing import Dict, Any, List
from app.config import settings, logger, hash_pii
from app.graph.state import RedactionState
from app.document.parser import DocxStructureParser
from app.document.chunker import IntelligentChunker, DocumentChunk
from app.detectors.regex_detector import DeterministicPIIDetector, PIIEntity
from app.detectors.llm_detector import LLMPIIDetector
from app.detectors.merger import EntityMerger
from app.memory.entity_store import EntityStore
from app.memory.vector_store import VectorEntityMemory
from app.memory.resolver import HybridEntityResolver
from app.generators.synthetic_identity import SyntheticIdentityGenerator
from app.document.redactor import DocxRedactor
from app.verification.verifier import DocumentVerificationAgent

# Shared singletons or factory holders
_parser = DocxStructureParser()
_chunker = IntelligentChunker(target_chunk_size=settings.chunk_size_chars)
_regex_detector = DeterministicPIIDetector()
_llm_detector = LLMPIIDetector()
_merger = EntityMerger()
_generator = SyntheticIdentityGenerator()
_redactor = DocxRedactor()
_verifier = DocumentVerificationAgent(_regex_detector)

def node_parse_and_chunk(state: RedactionState) -> Dict[str, Any]:
    """Parse document hierarchy and split into context-aware chunks."""
    start_time = time.time()
    source_path = state["source_file_path"]
    logger.info(f"Parsing document structure for: {os.path.basename(source_path)}")
    
    parsed = _parser.parse(source_path)
    chunks = _chunker.chunk_document(parsed)
    
    metrics = state.get("metrics", {})
    metrics["total_paragraphs"] = parsed.total_paragraphs
    metrics["total_tables"] = parsed.total_tables
    metrics["total_chunks"] = len(chunks)
    metrics["parse_time_sec"] = round(time.time() - start_time, 3)

    return {
        "document_id": parsed.document_id,
        "total_chunks": len(chunks),
        "metrics": metrics,
        "status": "chunked"
    }

def node_detect_and_resolve(state: RedactionState) -> Dict[str, Any]:
    """Execute hybrid detection and entity memory resolution across all chunks."""
    start_time = time.time()
    source_path = state["source_file_path"]
    parsed = _parser.parse(source_path)
    chunks = _chunker.chunk_document(parsed)

    entity_store = EntityStore()
    vector_memory = VectorEntityMemory()
    resolver = HybridEntityResolver(entity_store, vector_memory, _generator)

    all_detected_entities: List[Dict[str, Any]] = []
    type_counts: Dict[str, int] = {}
    llm_calls_count = 0
    regex_detections_count = 0
    reused_identities_count = 0
    new_identities_count = 0

    for idx, chunk in enumerate(chunks):
        chunk_text = chunk.text
        
        # 1. Deterministic Detection
        regex_ents = _regex_detector.detect(chunk_text)
        regex_detections_count += len(regex_ents)

        # 2. LLM Detection (if available and chunk contains candidate entity triggers)
        llm_ents: List[PIIEntity] = []
        if _llm_detector.is_available and _llm_detector.should_analyze_chunk(chunk_text):
            llm_ents = _llm_detector.detect(chunk_text)
            if llm_ents:
                llm_calls_count += 1


        # 3. Merge detections
        merged = _merger.merge(regex_ents, llm_ents, chunk_text)

        # 4. Resolve each entity through authoritative memory
        for ent in merged:
            ent_type = ent.pii_type
            type_counts[ent_type] = type_counts.get(ent_type, 0) + 1
            
            res = resolver.resolve(ent.text, ent_type, context=ent.context)
            if res.is_new:
                new_identities_count += 1
            else:
                reused_identities_count += 1

            all_detected_entities.append({
                "chunk_id": chunk.chunk_id,
                "entity_type": ent_type,
                "canonical_hash": hash_pii(ent.text),
                "fake_value": res.entity.fake_value,
                "confidence": res.confidence,
                "match_tier": res.match_tier,
                "source": ent.source
            })

    # Build authoritative replacement mapping: raw_canonical -> fake_value + raw_alias -> fake_value
    identity_mapping: Dict[str, str] = {}
    for entity in entity_store.get_all_entities():
        identity_mapping[entity.canonical_value] = entity.fake_value
        for alias in entity.aliases:
            identity_mapping[alias] = entity.fake_value

    metrics = state.get("metrics", {})
    metrics["type_counts"] = type_counts
    metrics["total_detected"] = len(all_detected_entities)
    metrics["regex_detections"] = regex_detections_count
    metrics["llm_calls"] = llm_calls_count
    metrics["reused_identities"] = reused_identities_count
    metrics["new_identities"] = new_identities_count
    metrics["detection_time_sec"] = round(time.time() - start_time, 3)

    return {
        "detected_entities": all_detected_entities,
        "identity_mapping": identity_mapping,
        "metrics": metrics,
        "status": "detected_and_resolved"
    }

def node_redact(state: RedactionState) -> Dict[str, Any]:
    """Apply run-level replacements in the DOCX file."""
    start_time = time.time()
    source_path = state["source_file_path"]
    output_path = state["output_file_path"]
    mapping = state.get("identity_mapping", {})

    logger.info(f"Applying redactions with {len(mapping)} entity mappings to {output_path}")
    redaction_stats = _redactor.redact_document(source_path, output_path, mapping)

    metrics = state.get("metrics", {})
    metrics["redaction_stats"] = redaction_stats
    metrics["redact_time_sec"] = round(time.time() - start_time, 3)

    return {
        "metrics": metrics,
        "status": "redacted"
    }

def node_verify(state: RedactionState) -> Dict[str, Any]:
    """Run automated verification checks on the output DOCX."""
    source_path = state["source_file_path"]
    output_path = state["output_file_path"]
    mapping = state.get("identity_mapping", {})

    # Reconstruct temporary entity store for verification
    v_store = EntityStore()
    for raw_val, fake_val in mapping.items():
        v_store.add_entity("UNKNOWN", raw_val, fake_val)

    v_result = _verifier.verify(source_path, output_path, v_store)

    metrics = state.get("metrics", {})
    metrics["verification_passed"] = v_result.passed
    metrics["verification_details"] = v_result.details

    return {
        "verification_results": v_result.model_dump(),
        "status": "verified" if v_result.passed else "verification_failed"
    }

def node_repair(state: RedactionState) -> Dict[str, Any]:
    """Repair loop if any unredacted leak was flagged during verification."""
    repair_count = state.get("repair_count", 0) + 1
    logger.warning(f"Executing repair pass #{repair_count}...")
    
    # Re-run redaction with complete mapping
    output_path = state["output_file_path"]
    mapping = state.get("identity_mapping", {})
    _redactor.redact_document(output_path, output_path, mapping)

    return {
        "repair_count": repair_count,
        "status": "repaired"
    }

def node_finalize(state: RedactionState) -> Dict[str, Any]:
    """Finalize workflow and generate summary stats."""
    metrics = state.get("metrics", {})
    metrics["pipeline_completed"] = True
    return {
        "metrics": metrics,
        "status": "completed"
    }
