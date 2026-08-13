from typing import List, Dict, Any
from app.detectors.regex_detector import PIIEntity

class EntityMerger:
    """Merges detections from deterministic regex and LLM detectors."""

    STRUCTURED_TYPES = {
        "EMAIL", "PHONE", "PAN", "SSN", "CREDIT_CARD", 
        "IP_ADDRESS", "DOB", "UPI_ID", "DP_ID", "CLIENT_ID", "ACCOUNT_NUMBER"
    }

    def merge(self, regex_entities: List[PIIEntity], llm_entities: List[PIIEntity], text: str = "") -> List[PIIEntity]:
        """Combine, prioritize, and deduplicate entities from multiple detection sources."""
        all_candidates: List[PIIEntity] = []

        # Add all regex entities with source tag
        for r_ent in regex_entities:
            all_candidates.append(r_ent)

        # Add LLM entities
        for l_ent in llm_entities:
            all_candidates.append(l_ent)

        if not all_candidates:
            return []

        # Sort candidates:
        # Prioritize:
        # 1. Deterministic structured types (EMAIL, PHONE, PAN, SSN, CC) from regex
        # 2. Longer spans
        # 3. Higher confidence
        def priority_key(ent: PIIEntity):
            is_deterministic_structured = (ent.source == "regex" and ent.pii_type in self.STRUCTURED_TYPES)
            span_len = ent.end - ent.start if ent.end > ent.start else len(ent.text)
            return (
                1 if is_deterministic_structured else 0,
                ent.confidence,
                span_len
            )

        # Sort descending by priority key
        sorted_candidates = sorted(all_candidates, key=priority_key, reverse=True)

        selected_entities: List[PIIEntity] = []

        for candidate in sorted_candidates:
            if candidate.start < 0 or candidate.end <= candidate.start:
                # If offsets are missing, try to find in text
                if text and candidate.text in text:
                    candidate.start = text.find(candidate.text)
                    candidate.end = candidate.start + len(candidate.text)
                else:
                    continue

            # Check overlap with already selected entities
            overlap = False
            for selected in selected_entities:
                # Two spans overlap if start < selected.end and end > selected.start
                if max(candidate.start, selected.start) < min(candidate.end, selected.end):
                    overlap = True
                    break

            if not overlap:
                selected_entities.append(candidate)

        # Return sorted by text start position
        return sorted(selected_entities, key=lambda e: e.start)
