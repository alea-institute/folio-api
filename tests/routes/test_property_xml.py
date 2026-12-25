"""Property XML stays well formed whatever text the ontology holds."""

from xml.etree import ElementTree

from fastapi import FastAPI
from fastapi.testclient import TestClient
from folio import OWLObjectProperty

from folio_api.routes import root

OWL = "{http://www.w3.org/2002/07/owl#}"
RDFS = "{http://www.w3.org/2000/01/rdf-schema#}"


class PropertyGraph:
    """Just enough of FOLIO for the entity routes to find one property."""

    classes = []

    def __init__(self, prop):
        self.object_properties = [prop]

    def __getitem__(self, iri):
        return None

    def get_property(self, iri):
        return self.object_properties[0] if iri == "p" else None


def test_property_xml_escapes_ontology_text():
    prop = OWLObjectProperty(
        iri='https://example.org/p?a=1&b="2"',
        label="Buyer & <Seller>",
        definition="Applies if x < y & y > z",
        sub_property_of=["https://example.org/parent?a&b"],
        domain=["https://example.org/domain?a&b"],
        range=["https://example.org/range?a&b"],
        inverse_of="https://example.org/inverse?a&b",
    )
    app = FastAPI()
    app.state.folio = PropertyGraph(prop)
    app.include_router(root.router)

    response = TestClient(app).get("/p/xml")

    assert response.status_code == 200
    element = ElementTree.fromstring(response.content).find(f"{OWL}ObjectProperty")
    assert element.get("IRI") == prop.iri
    assert element.findtext(f"{RDFS}label") == prop.label
    assert element.findtext(f"{RDFS}comment") == prop.definition
    for tag, iri in (
        ("SubObjectPropertyOf", prop.sub_property_of[0]),
        ("ObjectPropertyDomain", prop.domain[0]),
        ("ObjectPropertyRange", prop.range[0]),
        ("InverseObjectProperties", prop.inverse_of),
    ):
        assert element.find(f"{OWL}{tag}").get("IRI") == iri
