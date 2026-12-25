"""Filter the pinned ontology's connections by each name a property goes by."""

ACTOR_PLAYER = "R8CdMpOM0RmyrgCCvbpiLS0"


def test_every_name_of_a_property_selects_the_same_connections(client):
    def find(**filters):
        response = client.get(
            "/connections", params={"subject": ACTOR_PLAYER, **filters}
        )
        assert response.status_code == 200, response.text
        return response.json()

    every = find()
    properties = {
        triple["property"]["iri"]: triple["property"]["label"] for triple in every
    }
    assert properties
    for iri, label in properties.items():
        expected = [triple for triple in every if triple["property"]["iri"] == iri]
        for name in (iri, label, label.removeprefix("folio:")):
            assert find(property=name) == expected, name
