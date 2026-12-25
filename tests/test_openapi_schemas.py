"""Every JSON answer has a schema in the OpenAPI document, and keeps to it."""

import itertools

import pytest
from jsonschema import Draft202012Validator

LESSOR = "R8pNPutX0TN6DlEqkyZuxSw"  # A class with translations and one parent
LEASE = "R8RfDzMtuMPdmNTonmhBxu"
ACTOR = "R8CdMpOM0RmyrgCCvbpiLS0"  # A root with children, see-also links, and triples
OBSERVED = "R1us3pQhG9zkEb39dZHByB"
DRAFTED = "R6qohvM786wjw0MNQJg9Dq"
CLASSES, PROPERTIES = (LESSOR, LEASE, ACTOR), (OBSERVED, DRAFTED)


@pytest.fixture(scope="module")
def get(started_client):
    addresses = itertools.count(1)
    return lambda url: started_client.get(
        url, headers={"X-Forwarded-For": f"198.19.14.{next(addresses)}"}
    )


@pytest.fixture(scope="module")
def document(started_client):
    return started_client.get("/openapi.json").json()


def closed(schema):
    """Refuse fields that the schema doesn't name, unless it says others may follow."""
    if isinstance(schema, dict):
        schema = {key: closed(value) for key, value in schema.items()}
        if "properties" in schema:
            schema.setdefault("additionalProperties", False)
    elif isinstance(schema, list):
        schema = [closed(value) for value in schema]
    return schema


def json_answers(document):
    for path, operations in document["paths"].items():
        for status, answer in operations["get"]["responses"].items():
            for media_type, content in answer.get("content", {}).items():
                if "json" in media_type:
                    yield path, status, media_type, content


def problems(document, schema, value):
    validator = Draft202012Validator(
        {**closed(schema), "components": closed(document["components"])}
    )
    return [f"{e.json_path}: {e.message[:200]}" for e in validator.iter_errors(value)]


def test_every_json_answer_has_a_schema(document):
    missing = [
        f"{path} {status}"
        for path, status, _, content in json_answers(document)
        if not content.get("schema")
    ]
    assert missing == []


def test_every_example_keeps_to_its_schema(document):
    wrong = {}
    for path, status, _, content in json_answers(document):
        examples = [entry["value"] for entry in content.get("examples", {}).values()]
        if "example" in content:
            examples.append(content["example"])
        for example in examples:
            if found := problems(document, content["schema"], example):
                wrong[f"{path} {status}"] = found
    assert wrong == {}


def test_every_entity_in_an_example_exists(document, get):
    def entities(value):
        if isinstance(value, dict):
            if "iri" in value and "label" in value:
                yield value
            value = list(value.values())
        if isinstance(value, list):
            for item in value:
                yield from entities(item)

    shown = {
        entity["iri"]: entity["label"]
        for *_, content in json_answers(document)
        for entity in entities(content.get("example"))
    }
    assert len(shown) >= 4
    for iri, label in shown.items():
        response = get("/" + iri.rsplit("/", 1)[-1])
        assert response.status_code == 200, iri
        assert response.json()["iri"] == iri
        assert response.json()["label"] == label


@pytest.mark.parametrize(
    ("path", "urls"),
    [
        ("/info/health", ["/info/health"]),
        ("/{iri}", [f"/{iri}" for iri in CLASSES + PROPERTIES]),
        ("/{iri}/jsonld", [f"/{iri}/jsonld" for iri in CLASSES + PROPERTIES]),
        ("/connections", [f"/connections?subject={ACTOR}"]),
        (
            "/explore/api/entity-graph/{iri}",
            [
                f"/explore/api/entity-graph/{iri}?mode={mode}"
                for iri in CLASSES + PROPERTIES
                for mode in ("ancestors", "children")
            ],
        ),
        ("/taxonomy/actor_player", ["/taxonomy/actor_player"]),
        ("/taxonomy/branches", ["/taxonomy/branches"]),
        ("/properties/all", ["/properties/all"]),
        *(
            (
                f"/{kind}/tree/{part}/{{iri}}",
                [f"/{kind}/tree/{part}/{iri}" for iri in iris],
            )
            for kind, iris in (("taxonomy", CLASSES), ("properties", PROPERTIES))
            for part in ("node", "path")
        ),
        *(
            (
                f"/{kind}/tree/data",
                [
                    f"/{kind}/tree/data?node_id={node}&ontology={ontology}"
                    for node, ontology in ((iri, "folio"), ("%23", "folio"), ("%23", "canon"))
                ],
            )
            for kind, iri in (("taxonomy", ACTOR), ("properties", OBSERVED))
        ),
        (
            "/taxonomy/tree/search",
            [f"/taxonomy/tree/search?query={q}" for q in ("lease", "zzzz")],
        ),
        (
            "/properties/tree/search",
            [f"/properties/tree/search?query={q}" for q in ("draft", "zzzz")],
        ),
        ("/search/prefix", ["/search/prefix?query=lease&limit=20"]),
        ("/search/label", ["/search/label?query=lease"]),
        ("/search/definition", ["/search/definition?query=lease"]),
        ("/search/query", ["/search/query?label=lease"]),
        ("/search/query_properties", ["/search/query_properties?label=draft"]),
    ],
)
def test_real_answers_keep_to_their_schema(document, get, path, urls):
    declared = document["paths"][path]["get"]["responses"]["200"]["content"]
    for url in urls:
        response = get(url)
        assert response.status_code == 200, url
        media_type = response.headers["content-type"].partition(";")[0]
        assert declared[media_type]["schema"], path
        found = problems(document, declared[media_type]["schema"], response.json())
        assert found == [], url
