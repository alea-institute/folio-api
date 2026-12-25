"""Offline HTTP contract for the connections router."""

from collections.abc import AsyncIterator
from dataclasses import dataclass

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI

from folio_api.routes import connections

FOLIO_PREFIX = "https://folio.openlegalstandard.org/"
SUBJECT_ID = "RSyntheticSubject"
SUBJECT_IRI = f"{FOLIO_PREFIX}{SUBJECT_ID}"
PROPERTY_IRI = f"{FOLIO_PREFIX}RSyntheticProperty"
OBJECT_IRI = f"{FOLIO_PREFIX}RSyntheticObject"
MISSING_ID = "RSyntheticMissing"
MISSING_IRI = f"{FOLIO_PREFIX}{MISSING_ID}"

pytestmark = pytest.mark.asyncio


@pytest.mark.parametrize(
    ("subject", "expected_lookups"),
    [
        pytest.param(SUBJECT_IRI, [SUBJECT_IRI], id="full-iri"),
        pytest.param(SUBJECT_ID, [SUBJECT_ID, SUBJECT_IRI], id="short-id"),
    ],
)
async def test_connections_returns_triples(connections_client, subject, expected_lookups):
    client, folio = connections_client
    folio.triples = [
        (
            Entity(SUBJECT_IRI, "Example subject"),
            Entity(PROPERTY_IRI, "governs"),
            Entity(OBJECT_IRI, "Example object"),
        )
    ]

    response = await client.get("/connections", params={"subject": subject})

    assert response.status_code == 200, response.text
    assert response.json() == [
        {
            "subject": {"iri": SUBJECT_IRI, "label": "Example subject"},
            "property": {"iri": PROPERTY_IRI, "label": "governs"},
            "object": {"iri": OBJECT_IRI, "label": "Example object"},
        }
    ]
    assert folio.lookups == expected_lookups
    assert folio.searches == [(SUBJECT_IRI, None, None)]


@pytest.mark.parametrize(
    "filters",
    [
        pytest.param({"property": "governs"}, id="property-only"),
        pytest.param({"object": OBJECT_IRI}, id="object-only"),
        pytest.param({"property": PROPERTY_IRI, "object": OBJECT_IRI}, id="both"),
    ],
)
async def test_connections_forwards_filters_and_returns_empty_result(
    connections_client, filters
):
    client, folio = connections_client

    response = await client.get("/connections", params={"subject": SUBJECT_ID, **filters})

    assert response.status_code == 200, response.text
    assert response.json() == []
    assert folio.searches == [(SUBJECT_IRI, filters.get("property"), filters.get("object"))]


@pytest.mark.parametrize(
    ("subject", "expected_lookups"),
    [
        pytest.param(MISSING_IRI, [MISSING_IRI], id="full-iri"),
        pytest.param(MISSING_ID, [MISSING_ID, MISSING_IRI], id="short-id"),
    ],
)
async def test_connections_returns_404_for_missing_subject(
    connections_client, subject, expected_lookups
):
    client, folio = connections_client

    response = await client.get("/connections", params={"subject": subject})

    assert response.status_code == 404, response.text
    error = f"Subject not found: {subject}"
    assert response.json() == {"error": error, "detail": error}
    assert folio.lookups == expected_lookups
    assert folio.searches == []


@dataclass(frozen=True)
class Entity:
    iri: str
    label: str


class RecordingFolio:
    def __init__(self) -> None:
        self.subject = Entity(SUBJECT_IRI, "Example subject")
        self.object_properties: list[Entity] = []
        self.triples: list[tuple[Entity, Entity, Entity]] = []
        self.lookups: list[str] = []
        self.searches: list[tuple[str, str | None, str | None]] = []

    def __getitem__(self, iri: str) -> Entity | None:
        self.lookups.append(iri)
        return self.subject if iri == self.subject.iri else None

    def find_connections(
        self,
        *,
        subject_class: str,
        property_name: str | None,
        object_class: str | None,
    ) -> list[tuple[Entity, Entity, Entity]]:
        self.searches.append((subject_class, property_name, object_class))
        return self.triples


@pytest_asyncio.fixture
async def connections_client() -> AsyncIterator[tuple[httpx.AsyncClient, RecordingFolio]]:
    folio = RecordingFolio()
    app = FastAPI()
    app.state.folio = folio
    app.include_router(connections.router)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        yield client, folio


async def test_connections_accepts_the_property_name_the_pages_show(connections_client):
    """The site shows "governs" for a property stored as "folio:governs"."""
    client, folio = connections_client
    folio.object_properties = [Entity(PROPERTY_IRI, "folio:governs")]

    for name in ("governs", "folio:governs", PROPERTY_IRI, "unknown"):
        await client.get("/connections", params={"subject": SUBJECT_ID, "property": name})

    assert [name for _, name, _ in folio.searches] == [
        "folio:governs",
        "folio:governs",
        PROPERTY_IRI,
        "unknown",
    ]
