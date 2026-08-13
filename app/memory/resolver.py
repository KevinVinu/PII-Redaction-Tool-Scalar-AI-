import difflib
from typing import Optional, Tuple, List, Dict, Any
from app.config import settings, logger
from app.memory.entity_store import EntityStore, StoredEntity, normalize_text
from app.memory.vector_store import VectorEntityMemory
from app.generators.synthetic_identity import SyntheticIdentityGenerator

class ResolutionResult:
    def __init__(
        self,
        entity: StoredEntity,
        is_new: bool,
        match_tier: str,
        confidence: float
    ):
        self.entity = entity
        self.is_new = is_new
        self.match_tier = match_tier  # "exact", "normalized", "alias", "fuzzy", "vector", "new"
        self.confidence = confidence

class HybridEntityResolver:
    """Multi-tier hybrid resolution engine guaranteeing cross-document identity consistency."""

    def __init__(
        self,
        entity_store: Optional[EntityStore] = None,
        vector_memory: Optional[VectorEntityMemory] = None,
        generator: Optional[SyntheticIdentityGenerator] = None
    ):
        self.entity_store = entity_store if entity_store is not None else EntityStore()
        self.vector_memory = vector_memory if vector_memory is not None else VectorEntityMemory()
        self.generator = generator if generator is not None else SyntheticIdentityGenerator()


    def resolve(self, raw_value: str, entity_type: str, context: str = "") -> ResolutionResult:
        """
        Resolve a detected entity mention to an authoritative identity mapping.
        If already known, retrieve existing synthetic identity; otherwise generate and index a new one.
        """
        raw_val = raw_value.strip()
        norm_val = normalize_text(raw_val)
        ent_type = entity_type.upper().strip()

        # 1. Tier 1: Exact Match (1.0)
        for existing in self.entity_store.get_all_entities():
            if existing.entity_type == ent_type and existing.canonical_value == raw_val:
                existing.occurrence_count += 1
                return ResolutionResult(existing, is_new=False, match_tier="exact", confidence=1.0)

        # 2. Tier 2: Normalized String Match (0.98)
        existing = self.entity_store.get_by_canonical(raw_val)
        if existing and existing.entity_type == ent_type:
            existing.occurrence_count += 1
            return ResolutionResult(existing, is_new=False, match_tier="normalized", confidence=0.98)

        # 3. Tier 3: Alias Match (0.95)
        existing = self.entity_store.get_by_alias(raw_val)
        if existing and existing.entity_type == ent_type:
            existing.occurrence_count += 1
            return ResolutionResult(existing, is_new=False, match_tier="alias", confidence=0.95)

        # 4. Tier 4: Fuzzy / Honorific & Surname Matching (0.85 - 0.90)
        # Specially for PERSON names: "Mr. Hegde" -> "Kushal Subbayya Hegde"
        for candidate in self.entity_store.get_all_entities():
            if candidate.entity_type != ent_type:
                continue

            # Token overlap & surname check
            cand_tokens = normalize_text(candidate.canonical_value).split()
            norm_tokens = norm_val.split()

            if ent_type == "PERSON" and cand_tokens and norm_tokens:
                # Check if last name matches and prefix is honorific
                cand_last = cand_tokens[-1]
                norm_last = norm_tokens[-1]
                
                # If "Mr. Hegde" vs "Kushal Subbayya Hegde"
                if cand_last == norm_last and (len(norm_tokens) == 1 or norm_tokens[0] in ["mr", "ms", "mrs", "dr"]):
                    self.entity_store.add_alias(candidate.entity_id, raw_val)
                    self.vector_memory.add_alias(candidate.entity_id, raw_val, ent_type)
                    candidate.occurrence_count += 1
                    return ResolutionResult(candidate, is_new=False, match_tier="fuzzy_surname", confidence=0.92)

            # String similarity ratio (e.g. minor typos or punctuation differences)
            ratio = difflib.SequenceMatcher(None, norm_val, normalize_text(candidate.canonical_value)).ratio()
            if ratio >= settings.fuzzy_match_threshold:
                self.entity_store.add_alias(candidate.entity_id, raw_val)
                candidate.occurrence_count += 1
                return ResolutionResult(candidate, is_new=False, match_tier="fuzzy_string", confidence=ratio)

        # 5. Tier 5: Semantic Vector Memory (0.82 - 0.90)
        if self.vector_memory.is_available:
            vector_matches = self.vector_memory.search_similar(raw_val, entity_type=ent_type, top_k=1)
            if vector_matches:
                doc, sim, meta = vector_matches[0]
                if sim >= settings.vector_similarity_threshold:
                    matched_id = meta.get("entity_id")
                    candidate = self.entity_store.get_by_id(matched_id)
                    if candidate:
                        self.entity_store.add_alias(candidate.entity_id, raw_val)
                        candidate.occurrence_count += 1
                        return ResolutionResult(candidate, is_new=False, match_tier="vector_similarity", confidence=sim)

        # 6. Tier 6: New Entity Generation & Registration
        fake_replacement = self.generator.generate(ent_type, canonical_value=raw_val, context=context)
        new_entity = self.entity_store.add_entity(
            entity_type=ent_type,
            canonical_value=raw_val,
            fake_value=fake_replacement,
            confidence=1.0
        )
        # Register in vector memory
        self.vector_memory.add_entity(new_entity.entity_id, raw_val, ent_type)

        return ResolutionResult(new_entity, is_new=True, match_tier="new", confidence=1.0)
