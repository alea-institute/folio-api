"""OWL XML for one class, with every field that its JSON-LD has.

``OWLClass.to_owl_xml`` in folio-python leaves out the fields below, so a deprecated
class looked current. An element that a later release writes itself is not repeated.
"""

import lxml.etree
from folio import OWLClass

DC = "http://purl.org/dc/elements/1.1/"
MADS = "http://www.loc.gov/mads/rdf/v1#"
OWL = "http://www.w3.org/2002/07/owl#"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
SKOS = "http://www.w3.org/2004/02/skos/core#"
XSD = "http://www.w3.org/2001/XMLSchema#"

TEXT_FIELDS = (
    (RDFS, "comment", "comment"),
    (SKOS, "note", "notes"),
    (SKOS, "historyNote", "history_note"),
    (SKOS, "editorialNote", "editorial_note"),
    (SKOS, "inScheme", "in_scheme"),
    (DC, "identifier", "identifier"),
    (DC, "description", "description"),
    (DC, "source", "source"),
    (MADS, "country", "country"),
)


def class_owl_xml(owl_class: OWLClass) -> str:
    """Write a class as OWL XML."""
    element = owl_class.to_owl_element()

    def add(namespace: str, name: str, texts: list[str]) -> list:
        tag = f"{{{namespace}}}{name}"
        if element.find(tag) is not None:
            return []
        added = [lxml.etree.SubElement(element, tag) for _ in texts]
        for child, text in zip(added, texts):
            child.text = text
        return added

    if owl_class.deprecated:
        for child in add(OWL, "deprecated", ["true"]):
            child.set(f"{{{RDF}}}datatype", f"{XSD}boolean")
    for namespace, name, field in TEXT_FIELDS:
        value = getattr(owl_class, field)
        if value:
            add(namespace, name, value if isinstance(value, list) else [value])
    return lxml.etree.tostring(element, pretty_print=True, encoding="unicode")
