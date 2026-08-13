import pytest
from app.memory.entity_store import EntityStore
from app.memory.vector_store import VectorEntityMemory
from app.memory.resolver import HybridEntityResolver
from app.generators.synthetic_identity import SyntheticIdentityGenerator

def test_exact_and_normalized_matching():
    store = EntityStore()
    vec = VectorEntityMemory()
    gen = SyntheticIdentityGenerator()
    resolver = HybridEntityResolver(store, vec, gen)

    # First encounter
    res1 = resolver.resolve("Kushal Subbayya Hegde", "PERSON")
    assert res1.is_new is True
    fake_identity = res1.entity.fake_value

    # Second encounter: Exact match
    res2 = resolver.resolve("Kushal Subbayya Hegde", "PERSON")
    assert res2.is_new is False
    assert res2.match_tier == "exact"
    assert res2.entity.fake_value == fake_identity

    # Third encounter: Normalized match (case & whitespace difference)
    res3 = resolver.resolve("  kushal   subbayya hegde  ", "PERSON")
    assert res3.is_new is False
    assert res3.match_tier in ["exact", "normalized"]
    assert res3.entity.fake_value == fake_identity

def test_alias_and_surname_resolution():
    store = EntityStore()
    vec = VectorEntityMemory()
    gen = SyntheticIdentityGenerator()
    resolver = HybridEntityResolver(store, vec, gen)

    res_orig = resolver.resolve("Kushal Subbayya Hegde", "PERSON")
    fake_val = res_orig.entity.fake_value

    # Resolving "Mr. Hegde" should resolve to the same entity
    res_alias = resolver.resolve("Mr. Hegde", "PERSON")
    assert res_alias.is_new is False
    assert res_alias.entity.fake_value == fake_val
