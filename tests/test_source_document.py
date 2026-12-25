"""The server frees each parsed OWL file once its ontology is loaded."""


def test_no_loaded_ontology_keeps_its_source_document(started_client):
    entries = started_client.app.state.ontologies.entries
    assert set(entries) == {"folio", "canon"}
    for key, entry in entries.items():
        assert entry.folio.classes, key
        assert entry.folio.tree is None, key


def test_releasing_works_where_the_allocator_has_no_trim(monkeypatch):
    from folio_api.folio_compat import release_source_document

    class Ontology:
        tree = object()

    monkeypatch.setattr("ctypes.CDLL", lambda name: object())
    ontology = Ontology()
    release_source_document(ontology)
    assert ontology.tree is None
