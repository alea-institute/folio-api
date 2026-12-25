"""Paths from /taxonomy/tree/path must be walkable in the tree the explorer shows."""

from folio_api.ontologies import OWL_THING
from folio_api.routes import taxonomy


def _visible_classes(entry):
    """Every class reachable from the visible roots by opening tree nodes."""
    seen = set()
    pending = list(entry.root_class_iris)
    while pending:
        iri = pending.pop()
        if iri not in seen:
            seen.add(iri)
            pending.extend(entry.folio[iri].parent_class_of)
    return seen


def test_every_visible_class_has_a_path_the_tree_can_open(client):
    for entry in client.app.state.ontologies.entries.values():
        visible = _visible_classes(entry)
        for iri in visible:
            path = taxonomy._path_from_root(
                entry.folio, entry.folio[iri], entry.root_class_iris
            )
            assert path[0].iri in entry.root_class_iris
            assert path[-1].iri == iri
            for parent, child in zip(path, path[1:]):
                assert child.iri in parent.parent_class_of


def test_other_classes_keep_their_first_parent_chain(client):
    entry = client.app.state.ontologies["folio"]
    folio = entry.folio
    visible = _visible_classes(entry)
    hidden = [cls for cls in folio.classes if cls.iri not in visible]
    assert hidden
    for cls in hidden:
        expected = [cls]
        while (parents := expected[0].sub_class_of) and parents[0] != OWL_THING:
            if not (parent := folio[parents[0]]):
                break
            expected.insert(0, parent)
        path = taxonomy._path_from_root(folio, cls, entry.root_class_iris)
        assert [node.iri for node in path] == [node.iri for node in expected]


def test_employment_law_opens_under_area_of_law(client):
    folio = client.app.state.folio
    (employment_law,) = folio.get_by_label("Employment Law")
    identifier = employment_law.iri.rsplit("/", 1)[-1]
    response = client.get(f"/taxonomy/tree/path/{identifier}")
    assert response.status_code == 200
    assert [node["label"] for node in response.json()["path"]] == [
        "Area of Law",
        "Labor and Employment Law",
        "Employment Law",
    ]
