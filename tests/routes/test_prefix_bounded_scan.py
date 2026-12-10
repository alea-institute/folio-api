"""Exercise prefix search fallback and scan bounds without starting the full API."""

from dataclasses import dataclass

import httpx
import pytest
from fastapi import FastAPI
from folio import OWLClass, OWLObjectProperty

from folio_api.label_index import get_label_index
from folio_api.routes.search import router


@dataclass(eq=False)
class SyntheticOntology:
    classes: list[OWLClass]
    object_properties: list[OWLObjectProperty]
    prefixes: dict[str, list[OWLClass]]

    def search_by_prefix(self, query):
        return self.prefixes.get(query, [])


class CountingEntries:
    def __init__(self, entries):
        self.entries = entries
        self.visits = 0

    def __iter__(self):
        for entry in self.entries:
            self.visits += 1
            yield entry


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("query", "limit", "class_visits", "property_visits"),
    [
        pytest.param("CoN", 2, 0, 3, id="cap-below-prefix-count"),
        pytest.param("CoN", 3, 0, 4, id="cap-at-prefix-count"),
        pytest.param("CoN", 5, 6, 6, id="substring-fills-class-quota"),
        pytest.param("CoN", 10**30, 8, 8, id="cap-above-match-count"),
        pytest.param("cO\x00n", 5, 6, 6, id="per-field-fallback"),
    ],
)
async def test_prefix_limit_bounds_each_index_scan(
    query, limit, class_visits, property_visits, monkeypatch
):
    needle = query.lower()
    original = OWLClass(iri="original", label=f"{query} tract")
    lower = OWLClass(iri="lower", label=f"{needle} sent")
    title = OWLClass(iri="title", label=f"{query.title()} duct")
    ontology = SyntheticOntology(
        classes=[
            OWLClass(iri="noise", label="Noise"),
            lower,
            OWLClass(iri="alt", label="Alternative", alternative_labels=[needle]),
            OWLClass(iri="alt", label=f"duplicate {needle}"),
            title,
            OWLClass(iri="preferred", label="Preferred", preferred_label=needle),
            OWLClass(iri="tail", label=f"late {needle}"),
            original,
        ],
        object_properties=[
            OWLObjectProperty(iri="noise", label="Noise"),
            OWLObjectProperty(iri="z", label=f"first {needle}"),
            OWLObjectProperty(iri="z", label=f"second {needle}"),
            OWLObjectProperty(iri="a", label=f"third {needle}"),
            OWLObjectProperty(iri="y", label=f"fourth {needle}"),
            OWLObjectProperty(iri="b", label=f"fifth {needle}"),
            OWLObjectProperty(iri="x", label=f"sixth {needle}"),
            OWLObjectProperty(iri="c", label=f"seventh {needle}"),
        ],
        prefixes={
            query: [original],
            needle: [original, lower],
            query.title(): [lower, title],
        },
    )
    index = get_label_index(ontology)
    classes = CountingEntries(index.classes.entries)
    properties = CountingEntries(index.properties.entries)
    monkeypatch.setattr(index.classes, "entries", classes)
    monkeypatch.setattr(index.properties, "entries", properties)

    app = FastAPI()
    app.state.folio = ontology
    app.include_router(router)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        uncapped = await client.get("/search/prefix", params={"query": query})
        assert uncapped.status_code == 200, uncapped.text
        assert (classes.visits, properties.visits) == (8, 8)
        classes.visits = properties.visits = 0

        capped = await client.get(
            "/search/prefix", params={"query": query, "limit": limit}
        )

    assert capped.status_code == 200, capped.text
    full = uncapped.json()
    assert [item["iri"] for item in full["classes"]] == [
        "original", "lower", "title", "alt", "preferred", "tail"
    ]
    assert full["classes"][3]["label"] == "Alternative"
    assert [item["iri"] for item in full["properties"]] == ["z", "z", "a", "y", "b", "x", "c"]
    assert capped.json() == {key: items[:limit] for key, items in full.items()}
    assert (classes.visits, properties.visits) == (class_visits, property_visits)


@pytest.mark.asyncio
async def test_prefix_fallback_finds_classes_with_only_preferred_or_alternate_labels():
    ontology = SyntheticOntology(
        classes=[
            OWLClass(iri="preferred", preferred_label="Signed Contract Terms"),
            OWLClass(
                iri="alternate",
                alternative_labels=["Other name", "Civil Contract Forms"],
            ),
        ],
        object_properties=[],
        prefixes={},
    )
    app = FastAPI()
    app.state.folio = ontology
    app.include_router(router)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.get("/search/prefix", params={"query": "CoNTRACT"})

    assert response.status_code == 200, response.text
    classes = response.json()["classes"]
    assert [item["iri"] for item in classes] == ["preferred", "alternate"]
    preferred, alternate = classes
    assert preferred["label"] is None
    assert preferred["preferred_label"] == "Signed Contract Terms"
    assert preferred["alternative_labels"] == []
    assert alternate["label"] is None
    assert alternate["preferred_label"] is None
    assert alternate["alternative_labels"] == ["Other name", "Civil Contract Forms"]


def test_class_index_excludes_classes_without_usable_labels():
    ontology = SyntheticOntology(
        classes=[
            OWLClass(iri="missing"),
            OWLClass(iri="empty", label="", preferred_label="", alternative_labels=[""]),
            OWLClass(iri="ordinary", label="Ordinary"),
        ],
        object_properties=[],
        prefixes={},
    )

    assert [entry.entity.iri for entry in get_label_index(ontology).classes.entries] == [
        "ordinary"
    ]
