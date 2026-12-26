"""A class without a label, such as owl:Thing, is named by its IRI."""

import pytest
from folio import OWLClass

from folio_api.ontologies import OWL_THING, class_name

# folio:operators applies to every class, so its domain and range are owl:Thing.
OPERATORS = "RBeF5svD5xdsZlF7cggOBUa"


@pytest.mark.parametrize(
    ("iri", "label", "name"),
    [
        (OWL_THING, None, "owl:Thing"),
        ("https://folio.openlegalstandard.org/R1", None, "R1"),
        ("https://folio.openlegalstandard.org/R1", "", "R1"),
        ("https://folio.openlegalstandard.org/R1", "Lessor", "Lessor"),
    ],
)
def test_name(iri, label, name):
    assert class_name(OWLClass(iri=iri, label=label)) == name


def test_property_markdown_names_its_domain_and_range(client, folio):
    prop = folio.get_property(OPERATORS)
    assert prop.domain == prop.range == [OWL_THING]
    lines = client.get(f"/{OPERATORS}/markdown").text.splitlines()
    assert lines[lines.index("## Domain") + 2] == "- owl:Thing"
    assert lines[lines.index("## Range") + 2] == "- owl:Thing"


@pytest.mark.parametrize(
    "path", [f"/{OPERATORS}/html", f"/properties/property-details/{OPERATORS}"]
)
def test_property_views_name_their_domain_and_range(client, path):
    page = client.get(path)
    assert page.status_code == 200
    assert page.text.count(">owl:Thing</a>") == 2
    assert ">Unnamed</a>" not in page.text


def test_property_data_names_its_domain_and_range(client):
    data = client.get(f"/properties/tree/node/{OPERATORS}").json()
    for field in ("domain_classes", "range_classes"):
        assert [each["label"] for each in data[field]] == ["owl:Thing"]


def test_entity_graph_names_the_class(client):
    graph = client.get("/explore/api/entity-graph/owl%23Thing").json()
    assert graph["selected"]["label"] == "owl:Thing"


@pytest.mark.parametrize(
    "path", ["/owl%23Thing/html", "/taxonomy/class-details/owl%23Thing"]
)
def test_its_own_views_name_the_class(client, path):
    page = client.get(path)
    assert page.status_code == 200
    assert "owl:Thing</h" in page.text
    assert "Unnamed Class" not in page.text


def test_its_own_markdown_names_the_class(client):
    assert client.get("/owl%23Thing/markdown").text.startswith("# owl:Thing\n")
