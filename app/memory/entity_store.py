from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field

class StoredEntity(BaseModel):
    entity_id: str
    entity_type: str
    canonical_value: str
    aliases: List[str] = Field(default_factory=list)
    fake_value: str
    confidence: float = 1.0
    occurrence_count: int = 1
    metadata: Dict[str, Any] = Field(default_factory=dict)

def normalize_text(text: str) -> str:
    """Normalize string for robust entity matching (lowercase, whitespace collapse, punctuation trim)."""
    import re
    if not text:
        return ""
    clean = re.sub(r'[\.\,\-\_\:\;\'\"]', ' ', text.lower())
    return " ".join(clean.split())

class EntityStore:
    """In-memory authoritative registry and index for resolved PII entities."""

    def __init__(self):
        self._entities: Dict[str, StoredEntity] = {}  # entity_id -> StoredEntity
        self._canonical_index: Dict[str, str] = {}    # normalized_canonical -> entity_id
        self._alias_index: Dict[str, str] = {}        # normalized_alias -> entity_id
        self._counter: int = 0

    def add_entity(
        self,
        entity_type: str,
        canonical_value: str,
        fake_value: str,
        aliases: Optional[List[str]] = None,
        confidence: float = 1.0,
        metadata: Optional[Dict[str, Any]] = None
    ) -> StoredEntity:
        """Register a new entity mapping."""
        self._counter += 1
        entity_id = f"{entity_type.lower()}_{self._counter:04d}"
        
        stored = StoredEntity(
            entity_id=entity_id,
            entity_type=entity_type.upper(),
            canonical_value=canonical_value.strip(),
            aliases=aliases or [],
            fake_value=fake_value.strip(),
            confidence=confidence,
            occurrence_count=1,
            metadata=metadata or {}
        )

        self._entities[entity_id] = stored
        self._canonical_index[normalize_text(canonical_value)] = entity_id

        if aliases:
            for alias in aliases:
                self._alias_index[normalize_text(alias)] = entity_id

        return stored

    def add_alias(self, entity_id: str, alias: str):
        """Add an alias to an existing entity."""
        if entity_id in self._entities:
            entity = self._entities[entity_id]
            if alias not in entity.aliases:
                entity.aliases.append(alias)
            self._alias_index[normalize_text(alias)] = entity_id

    def get_by_id(self, entity_id: str) -> Optional[StoredEntity]:
        return self._entities.get(entity_id)

    def get_by_canonical(self, canonical_value: str) -> Optional[StoredEntity]:
        norm = normalize_text(canonical_value)
        ent_id = self._canonical_index.get(norm)
        if ent_id:
            return self._entities.get(ent_id)
        return None

    def get_by_alias(self, alias_value: str) -> Optional[StoredEntity]:
        norm = normalize_text(alias_value)
        ent_id = self._alias_index.get(norm)
        if ent_id:
            return self._entities.get(ent_id)
        return None

    def get_all_entities(self) -> List[StoredEntity]:
        return list(self._entities.values())

    def to_dict(self) -> Dict[str, Any]:
        return {eid: ent.model_dump() for eid, ent in self._entities.items()}

    def __len__(self):
        return len(self._entities)
