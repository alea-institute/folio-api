import asyncio
import logging
from unittest.mock import Mock

import pytest

from folio_api import ontologies


@pytest.mark.asyncio
async def test_canon_settles_when_cache_cleanup_raises(monkeypatch, caplog):
    folio_entry = ontologies.OntologyEntry(
        key="folio",
        folio=Mock(spec=ontologies.FOLIO),
        iri_base=ontologies.FOLIO_IRI_BASE,
        root_class_iris=(),
        hidden_root_property_iris=frozenset(),
        property_children={},
    )
    registry = ontologies.OntologyRegistry(folio_entry)
    build_error = ValueError("broken Canon")
    cleanup_error = RuntimeError("cache cleanup failed")
    monkeypatch.setattr(ontologies, "build_canon_entry", Mock(side_effect=build_error))
    monkeypatch.setattr(ontologies, "remove_canon_cache", Mock(side_effect=cleanup_error))
    monkeypatch.setattr(logging.getLogger("folio_api"), "propagate", True)

    with caplog.at_level(logging.WARNING, logger="folio_api"):
        _, state = await asyncio.wait_for(
            asyncio.gather(registry.load_canon(), registry.wait_until_settled()),
            timeout=0.5,
        )

    assert state == "failed"
    assert registry.get("canon") is None
    assert registry["folio"] is folio_entry
    warning, = (record for record in caplog.records if record.name == "folio_api")
    assert str(cleanup_error) in warning.getMessage()
    assert warning.exc_info is not None
    assert warning.exc_info[1] is build_error
