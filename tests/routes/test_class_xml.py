"""A class's XML holds every field that its JSON-LD holds."""

from xml.etree import ElementTree

import pytest
from folio import OWLClass

from folio_api.rendering.owl_xml import class_owl_xml

BASE = "https://folio.openlegalstandard.org/"
DEPRECATED = "RB5sX0eYUvbTbR6qt2Levhm"
OWL = "{http://www.w3.org/2002/07/owl#}"
RDF = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"
# Terms of the JSON-LD document that hold plain text
TERMS = {
    "rdfs:comment": "{http://www.w3.org/2000/01/rdf-schema#}comment",
    "skos:note": "{http://www.w3.org/2004/02/skos/core#}note",
    "skos:historyNote": "{http://www.w3.org/2004/02/skos/core#}historyNote",
    "skos:editorialNote": "{http://www.w3.org/2004/02/skos/core#}editorialNote",
    "skos:inScheme": "{http://www.w3.org/2004/02/skos/core#}inScheme",
    "dc:identifier": "{http://purl.org/dc/elements/1.1/}identifier",
    "dc:description": "{http://purl.org/dc/elements/1.1/}description",
    "dc:source": "{http://purl.org/dc/elements/1.1/}source",
    "v1:country": "{http://www.loc.gov/mads/rdf/v1#}country",
}


def test_a_deprecated_class_says_so_in_its_xml(client, folio):
    assert folio[DEPRECATED].deprecated
    response = client.get(f"/{DEPRECATED}/xml")
    assert response.status_code == 200
    element = ElementTree.fromstring(response.content).find(f"{OWL}deprecated")
    assert element is not None and element.text == "true"
    assert element.get(f"{RDF}datatype").endswith("#boolean")


def test_a_current_class_has_no_deprecated_element(client):
    response = client.get("/R8pNPutX0TN6DlEqkyZuxSw/xml")
    assert ElementTree.fromstring(response.content).find(f"{OWL}deprecated") is None


@pytest.mark.parametrize("term", TERMS)
def test_xml_holds_the_text_that_jsonld_holds(folio, term):
    compared = 0
    for owl_class in folio.classes:
        texts = owl_class.to_jsonld().get(term)
        if texts is None:
            continue
        texts = texts if isinstance(texts, list) else [texts]
        document = ElementTree.fromstring(class_owl_xml(owl_class))
        found = [element.text for element in document.findall(TERMS[term])]
        assert found == texts, owl_class.iri
        compared += 1
        if compared == 50:
            break
    assert compared


def test_an_element_that_the_library_writes_is_not_repeated(monkeypatch):
    write = OWLClass.to_owl_element

    def later_release(self):
        element = write(self)
        child = element.makeelement("{http://purl.org/dc/elements/1.1/}identifier")
        child.text = self.identifier
        element.append(child)
        return element

    monkeypatch.setattr(OWLClass, "to_owl_element", later_release)
    owl_class = OWLClass(iri=f"{BASE}x", label="A & B", identifier="<1>")
    document = ElementTree.fromstring(class_owl_xml(owl_class))
    found = [element.text for element in document.findall(TERMS["dc:identifier"])]
    assert found == ["<1>"]
