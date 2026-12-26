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


def test_the_property_list_names_the_domain_and_range(client):
    page = client.get("/properties/browse").text
    assert "Domain: owl:Thing" in page and "Range: owl:Thing" in page
    assert "owl#Thing" not in page.replace("2002/07/owl#Thing", "")


def test_the_graph_of_a_property_names_its_domain_and_range(folio):
    from folio_api.rendering import get_property_neighbors

    nodes, _ = get_property_neighbors(folio.get_property(OPERATORS), folio)
    assert [n["label"] for n in nodes if n["id"] == OWL_THING] == ["owl:Thing"]


def test_the_graph_of_a_class_names_it(folio):
    from folio_api.rendering import get_node_neighbors

    top_level = folio["R8CdMpOM0RmyrgCCvbpiLS0"]
    for owl_class in (top_level, folio[OWL_THING]):
        nodes, _ = get_node_neighbors(owl_class, folio)
        assert [n["label"] for n in nodes if n["id"] == OWL_THING] == ["owl:Thing"]


def test_its_path_names_it(client):
    path = client.get("/taxonomy/tree/path/owl%23Thing").json()["path"]
    assert [each["label"] for each in path] == ["owl:Thing"]


def test_the_data_of_a_top_level_class_names_its_parent(client):
    data = client.get("/taxonomy/tree/node/R8CdMpOM0RmyrgCCvbpiLS0").json()
    assert [each["label"] for each in data["parents"]] == ["owl:Thing"]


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
