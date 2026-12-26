"""
Basic HTML template for direct rendering of FOLIO class information in a
user-friendly format.  Don't do this at home.
"""

# imports
import json
from typing import Dict, List, Tuple

# packages
from folio import FOLIO, OWLClass, OWLObjectProperty


def strip_folio_prefix(label: str) -> str:
    """Strip the 'folio:' prefix from property labels for human-readable display.

    INTERIM FIX: Remove this function once https://github.com/alea-institute/FOLIO/pull/5
    is merged and folio-python is updated with human-readable rdfs:label values.
    At that point, also remove the Jinja2 filter registration in api.py and all
    template usages of |strip_folio_prefix.
    """
    if label and label.startswith("folio:"):
        return label[6:]
    return label or ""


def english_alternative_labels(obj) -> List[str]:
    """Return the truly-English alternative labels for an OWL class or property.

    folio-python ≥0.3.5 conflates non-English translations into the
    `alternative_labels` list (alongside the dedicated `translations` dict).
    Without filtering, the "Alternative Labels" UI redundantly shows
    "Droit de la franchise", "Franchiserecht", etc. that are already in the
    Translations panel.

    Strict subtraction: drop any altLabel value present in translations.values()
    (any language). Works on both raw OWL objects and the dict shape that
    routes hand to templates.
    """
    if isinstance(obj, dict):
        alt = obj.get("alternative_labels") or []
        translations = obj.get("translations") or {}
    else:
        alt = getattr(obj, "alternative_labels", None) or []
        translations = getattr(obj, "translations", None) or {}
    translation_values = set(translations.values()) if translations else set()
    return [a for a in alt if a not in translation_values]


def format_label(owl_class: OWLClass) -> str:
    """
    Format the label of the class for display  in HTML.
     - Order: preferred_label, label, alt label, IRI

    Args:
        owl_class (OWLClass): FOLIO OWLClass object

    Returns:
        str: Formatted label
    """
    if owl_class.preferred_label:
        return owl_class.preferred_label
    elif owl_class.label:
        return owl_class.label
    else:
        english_alts = english_alternative_labels(owl_class)
        if english_alts:
            return english_alts[0]
        return owl_class.iri


def format_description(owl_class: OWLClass) -> str:
    """
    Format the description of the class for display in HTML.

    Args:
        owl_class (OWLClass): FOLIO OWLClass object

    Returns:
        str: Formatted description
    """

    if owl_class.label and owl_class.definition:
        return owl_class.label + " - " + owl_class.definition
    elif owl_class.label:
        return owl_class.label
    elif owl_class.definition:
        return owl_class.definition
    else:
        return "No description available."


def get_node_neighbors(
    owl_class: OWLClass, folio_graph: FOLIO
) -> Tuple[List[Dict], List[Dict]]:
    """
    Get the neighbors of a class in the FOLIO graph.

    Args:
        owl_class (OWLClass): FOLIO OWLClass object
        folio_graph (FOLIO): FOLIO graph object

    Returns:
        Tuple[List[Dict], List[Dict]]: Tuple with lists of nodes and edges
    """
    # Imported here, because folio_api.ontologies reads this package.
    from folio_api.ontologies import OWL_THING, class_name

    nodes = {}
    edges = []

    # add self with additional fields
    nodes[owl_class.iri] = {
        "id": owl_class.iri,
        "label": class_name(owl_class),
        "description": format_description(owl_class),
        "color": "#000000",
        "relationship": "self",
        # Add the enhanced fields
        "country": owl_class.country if hasattr(owl_class, "country") else None,
        "source": owl_class.source if hasattr(owl_class, "source") else None,
        "in_scheme": owl_class.in_scheme if hasattr(owl_class, "in_scheme") else None,
    }

    # add sub_class_of parents
    for sub_class in owl_class.sub_class_of:
        if folio_graph[sub_class]:
            label = class_name(folio_graph[sub_class])
            if sub_class == OWL_THING:
                description = "The root class in the OWL hierarchy"
            else:
                description = format_description(folio_graph[sub_class])

            nodes[sub_class] = {
                "id": sub_class,
                "label": label,
                "description": description,
                "color": "#000000",
                "relationship": "sub_class_of",
            }
            edges.append(
                {"source": sub_class, "target": owl_class.iri, "type": "sub_class_of"}
            )

    # add parent_class_of children
    for parent_class in owl_class.parent_class_of:
        if folio_graph[parent_class]:
            # Get label and description with fallbacks
            label = (
                folio_graph[parent_class].label
                or parent_class.split("#")[-1]
                or parent_class.split("/")[-1]
                or "Unnamed"
            )
            description = format_description(folio_graph[parent_class])

            nodes[parent_class] = {
                "id": parent_class,
                "label": label,
                "description": description,
                "color": "#000000",
                "relationship": "parent_class_of",
            }
            edges.append(
                {
                    "source": owl_class.iri,
                    "target": parent_class,
                    "type": "parent_class_of",
                }
            )

    # add see_also relationships - now with better IRI support
    for see_also in owl_class.see_also:
        # Check if it's a proper IRI with http prefixes that could be found in our graph
        if see_also.startswith("http"):
            # Only add to graph if we can find it in our FOLIO graph
            if folio_graph[see_also]:
                # Get label and description with fallbacks
                label = (
                    folio_graph[see_also].label
                    or see_also.split("#")[-1]
                    or see_also.split("/")[-1]
                    or "Unnamed"
                )
                description = format_description(folio_graph[see_also])

                # Add additional properties if available
                country = (
                    folio_graph[see_also].country
                    if hasattr(folio_graph[see_also], "country")
                    else None
                )
                source = (
                    folio_graph[see_also].source
                    if hasattr(folio_graph[see_also], "source")
                    else None
                )
                in_scheme = (
                    folio_graph[see_also].in_scheme
                    if hasattr(folio_graph[see_also], "in_scheme")
                    else None
                )

                nodes[see_also] = {
                    "id": see_also,
                    "label": label,
                    "description": description,
                    "color": "#000000",
                    "relationship": "see_also",
                    "country": country,
                    "source": source,
                    "in_scheme": in_scheme,
                    "is_external": False,
                }
                edges.append(
                    {"source": owl_class.iri, "target": see_also, "type": "see_also"}
                )
            else:
                # This is an external link we don't have in our ontology
                # Still add it to the visualization but mark it as external
                label = see_also.split("/")[-1] or "External Resource"
                nodes[see_also] = {
                    "id": see_also,
                    "label": label,
                    "description": "External reference",
                    "color": "#FFC107",  # Use a distinctive color for external references
                    "relationship": "see_also",
                    "is_external": True,
                    "url": see_also,
                }
                edges.append(
                    {"source": owl_class.iri, "target": see_also, "type": "see_also"}
                )
        else:
            # For plain text see_also references, no need to add to graph
            continue

    # add is_defined_by
    if owl_class.is_defined_by:
        if folio_graph[owl_class.is_defined_by]:
            # Get label and description with fallbacks
            is_defined_by = owl_class.is_defined_by
            label = (
                folio_graph[is_defined_by].label
                or is_defined_by.split("#")[-1]
                or is_defined_by.split("/")[-1]
                or "Unnamed"
            )
            description = format_description(folio_graph[is_defined_by])

            nodes[is_defined_by] = {
                "id": is_defined_by,
                "label": label,
                "description": description,
                "color": "#000000",
                "relationship": "is_defined_by",
            }
            edges.append(
                {
                    "source": owl_class.iri,
                    "target": owl_class.is_defined_by,
                    "type": "is_defined_by",
                }
            )

    return list(nodes.values()), edges


def format_property_label(prop: OWLObjectProperty) -> str:
    """
    Format the label of an object property for display in HTML.

    Args:
        prop (OWLObjectProperty): FOLIO OWLObjectProperty object

    Returns:
        str: Formatted label
    """
    # INTERIM: strip_folio_prefix calls can be removed once FOLIO PR #5 is merged
    if prop.preferred_label:
        return strip_folio_prefix(prop.preferred_label)
    elif prop.label:
        return strip_folio_prefix(prop.label)
    else:
        english_alts = english_alternative_labels(prop)
        if english_alts:
            return strip_folio_prefix(english_alts[0])
        return prop.iri


def format_property_description(prop: OWLObjectProperty) -> str:
    """
    Format the description of an object property for display in HTML.

    Args:
        prop (OWLObjectProperty): FOLIO OWLObjectProperty object

    Returns:
        str: Formatted description
    """
    # INTERIM: strip_folio_prefix calls can be removed once FOLIO PR #5 is merged
    label = strip_folio_prefix(prop.label) if prop.label else None
    if label and prop.definition:
        return label + " - " + prop.definition
    elif label:
        return label
    elif prop.definition:
        return prop.definition
    else:
        return "No description available."


def get_property_neighbors(
    prop: OWLObjectProperty,
    folio_graph: FOLIO,
    property_children: Dict[str, List[OWLObjectProperty]] = None,
) -> Tuple[List[Dict], List[Dict]]:
    """
    Get the neighbors of an object property for Cytoscape visualization.

    Args:
        prop (OWLObjectProperty): FOLIO OWLObjectProperty object
        folio_graph (FOLIO): FOLIO graph object
        property_children (Dict): Pre-computed reverse index of parent->children

    Returns:
        Tuple[List[Dict], List[Dict]]: Tuple with lists of nodes and edges
    """
    # Imported here, because folio_api.ontologies reads this package.
    from folio_api.ontologies import class_name

    nodes = {}
    edges = []

    # Add self
    # INTERIM: strip_folio_prefix calls in this function can be removed once FOLIO PR #5 is merged
    nodes[prop.iri] = {
        "id": prop.iri,
        "label": strip_folio_prefix(prop.label or prop.iri),
        "description": format_property_description(prop),
        "color": "#000000",
        "relationship": "self",
        "entity_type": "property",
    }

    # Add parent properties (via sub_property_of)
    for parent_iri in prop.sub_property_of:
        if parent_iri == "http://www.w3.org/2002/07/owl#topObjectProperty":
            continue
        parent = folio_graph.get_property(parent_iri)
        if parent:
            nodes[parent_iri] = {
                "id": parent_iri,
                "label": strip_folio_prefix(parent.label or parent_iri.split("/")[-1]),
                "description": format_property_description(parent),
                "color": "#000000",
                "relationship": "sub_property_of",
                "entity_type": "property",
            }
            edges.append(
                {"source": parent_iri, "target": prop.iri, "type": "sub_property_of"}
            )

    # Add child properties (reverse lookup)
    children = []
    if property_children is not None:
        children = property_children.get(prop.iri, [])
    else:
        # Fallback: scan all properties
        for p in folio_graph.object_properties:
            if prop.iri in p.sub_property_of:
                children.append(p)

    for child in children:
        nodes[child.iri] = {
            "id": child.iri,
            "label": strip_folio_prefix(child.label or child.iri.split("/")[-1]),
            "description": format_property_description(child),
            "color": "#000000",
            "relationship": "child_property",
            "entity_type": "property",
        }
        edges.append(
            {"source": prop.iri, "target": child.iri, "type": "child_property"}
        )

    # Add domain classes
    for domain_iri in prop.domain:
        domain_class = folio_graph[domain_iri]
        if domain_class:
            nodes[domain_iri] = {
                "id": domain_iri,
                "label": class_name(domain_class),
                "description": format_description(domain_class),
                "color": "#0D9488",
                "relationship": "domain",
                "entity_type": "class",
            }
            edges.append(
                {"source": domain_iri, "target": prop.iri, "type": "domain"}
            )

    # Add range classes
    for range_iri in prop.range:
        range_class = folio_graph[range_iri]
        if range_class:
            nodes[range_iri] = {
                "id": range_iri,
                "label": class_name(range_class),
                "description": format_description(range_class),
                "color": "#EA580C",
                "relationship": "range",
                "entity_type": "class",
            }
            edges.append(
                {"source": prop.iri, "target": range_iri, "type": "range"}
            )

    # Add inverse property
    if prop.inverse_of:
        inverse = folio_graph.get_property(prop.inverse_of)
        if inverse:
            nodes[prop.inverse_of] = {
                "id": prop.inverse_of,
                "label": strip_folio_prefix(inverse.label or prop.inverse_of.split("/")[-1]),
                "description": format_property_description(inverse),
                "color": "#7C3AED",
                "relationship": "inverse_of",
                "entity_type": "property",
            }
            edges.append(
                {"source": prop.iri, "target": prop.inverse_of, "type": "inverse_of"}
            )

    return list(nodes.values()), edges


def render_tailwind_html(
    owl_class: OWLClass, folio_graph: FOLIO, config: dict = None
) -> str:
    """
    Render a complete HTML document with the class information
    in a user-friendly format using Tailwind CSS.

    Args:
        owl_class (OWLClass): FOLIO OWLClass object
        folio_graph (FOLIO): FOLIO graph object

    Returns:
        str: HTML document as a string
    """
    # get graph data
    nodes, edges = get_node_neighbors(owl_class, folio_graph)
    node_js = f"var nodes = {json.dumps(nodes)};"
    edge_js = f"var edges = {json.dumps(edges)};"

    # HTML template
    return f"""
<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        
        <!-- Security: Content Security Policy -->
        <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' 'unsafe-inline' cdn.tailwindcss.com cdnjs.cloudflare.com; style-src 'self' 'unsafe-inline' fonts.googleapis.com; font-src 'self' fonts.gstatic.com; img-src 'self' https://openlegalstandard.org data:;">
        
        <title>{format_label(owl_class)} - FOLIO Ontology</title>
        
        <!-- Resource Preloading/Optimization -->
        <link rel="preconnect" href="https://cdnjs.cloudflare.com" crossorigin>
        <link rel="preconnect" href="https://fonts.googleapis.com" crossorigin>
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link rel="preload" href="/static/css/styles.css" as="style">
        <link rel="preload" href="/static/js/copy_iri.js" as="script">
        
        <!-- Critical scripts loaded with high priority -->
        <script src="https://cdn.tailwindcss.com?plugins=forms,typography,aspect-ratio"></script>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/jquery/3.7.1/jquery.min.js" integrity="sha512-v2CJ7UaYy4JwqLDIrZUI/4hqeoQieOmAZNXBeQyjo21dadnwR+8ZaIJVT8EE2iyI61OV8e6M8PP2/4hpQINQ/g==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/typeahead.js/0.11.1/typeahead.bundle.min.js" integrity="sha512-qOBWNAMfkz+vXXgbh0Wz7qYSLZp6c14R0bZeVX2TdQxWpuKr6yHjBIM69fcF8Ve4GUX6B6AKRQJqiiAmwvmUmQ==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
        
        <!-- Non-critical scripts loaded with lower priority and defer -->
        <script src="https://cdnjs.cloudflare.com/ajax/libs/cytoscape/3.31.2/cytoscape.min.js" integrity="sha512-Rjwq+hpL29wg7pieBf5SnXryZHHVSPZ75BtfgoBQJWvFOeh2j34AmAObOri1S51J1MdrW/gesC1kBejhOzvU6Q==" crossorigin="anonymous" referrerpolicy="no-referrer" defer></script>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/dagre/0.8.5/dagre.min.js" integrity="sha512-psLUZfcgPmi012lcpVHkWoOqyztollwCGu4w/mXijFMK/YcdUdP06voJNVOJ7f/dUIlO2tGlDLuypRyXX2lcvQ==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/popper.js/2.9.2/umd/popper.min.js" integrity="sha512-2rNj2KJ+D8s1ceNasTIex6z4HWyOnEYLVC3FigGOmyQCZc2eBXKgOxQmo3oKLHyfcj53uz4QMsRCWNbLd32Q1g==" crossorigin="anonymous" referrerpolicy="no-referrer" defer></script>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/tippy.js/6.3.7/tippy.umd.min.js" integrity="sha512-2TtfktSlvvPzopzBA49C+MX6sdc7ykHGbBQUTH8Vk78YpkXVD5r6vrNU+nOmhhl1MyTWdVfxXdZfyFsvBvOllw==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
        <meta name="description" content="{format_description(owl_class)}">
        <meta name="author" content="FOLIO - The Federated Open Legal Information Ontology">
        <meta name="keywords" content="legal, ontology, standard, open, information, {
        format_label(owl_class)
    }">
        <meta name="robots" content="index, follow">
        <meta property="og:title" content="{format_label(owl_class)} - FOLIO Ontology">
        <meta property="og:description" content="{format_description(owl_class)}">
        <meta property="og:type" content="website">
        <meta property="og:url" content="{owl_class.iri}">
        <meta property="og:image" content="https://openlegalstandard.org/_astro/soli-2x1-accent.DYUFAzgH_1CFhgX.webp">
        <meta property="og:image:alt" content="FOLIO Logo">
        <meta property="og:image:width" content="400">
        <meta property="og:site_name" content="FOLIO - The Federated Open Legal Information Ontology">
        <link rel="stylesheet" href="/static/css/styles.css">
        <!-- If static files don't load, fall back to inline CSS -->
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Public+Sans:ital,wght@0,100..900;1,100..900&display=swap');
            :root {{
                --font-sans: 'Public Sans Variable';
                --font-serif: 'Public Sans Variable';
                --font-heading: 'Public Sans Variable';
                --color-primary: rgb(24 70 120);
                --color-secondary: rgb(134, 147, 171);
                --color-accent: rgb(234, 82, 111);
                --color-text-heading: rgb(0 0 0);
                --color-text-default: rgb(16 16 16);
                --color-text-muted: rgb(16 16 16 / 66%);
                --color-bg-page: rgb(255 255 255);
                --color-bg-page-dark: rgb(12 35 60);
            }}
        </style>
    </head>
    <body class="font-['Public_Sans'] bg-gray-100 min-h-screen">
        <!-- Progressive Enhancement: Support for browsers without JavaScript -->
        <noscript>
            <div style="background-color: #fff3cd; color: #856404; padding: 1rem; margin-bottom: 1rem; border: 1px solid #ffeeba; border-radius: 0.25rem;">
                <strong>Notice:</strong> Some features of this page (interactive visualizations and search) require JavaScript. 
                Basic navigation and content viewing will still work without JavaScript.
            </div>
        </noscript>
        
        <header class="bg-[--color-primary] py-6 text-white">
            <div class="container mx-auto px-4">
                <div class="flex justify-between items-start">
                    <div>
                        <h1 class="text-3xl font-bold mb-2">{
        format_label(owl_class)
    }</h1>
                        <p class="text-xl text-white opacity-80">{
        format_description(owl_class)
    }</p>
                    </div>
                    <div class="hidden md:block header-buttons">
                        <a href="https://openlegalstandard.org/" target="_blank" class="inline-block bg-white text-[--color-primary] font-semibold px-4 py-2 rounded hover:bg-opacity-90 transition-colors duration-200 mr-2">FOLIO Website</a>
                        <a href="https://openlegalstandard.org/education/" target="_blank" class="inline-block bg-transparent text-white border border-white font-semibold px-4 py-2 rounded hover:bg-white hover:bg-opacity-10 transition-colors duration-200">Learn More</a>
                    </div>
                </div>
                
                <div class="mt-6 max-w-3xl">
                    <div class="relative">
                        <label for="search-input" class="sr-only">Search for FOLIO classes</label>
                        <input id="search-input" type="text" placeholder="Search for FOLIO classes..." class="w-full p-3 rounded-lg border border-white focus:outline-none focus:ring-2 focus:ring-white focus:ring-opacity-50 text-gray-800">
                        <div id="search-results" class="absolute top-14 left-0 w-full bg-white dark:bg-[--color-bg-page] shadow-lg rounded-lg overflow-hidden mt-2 border border-[--color-secondary] border-opacity-20"></div>
                        
                        <!-- Progressive enhancement: Alternative search for non-JS browsers -->
                        <noscript>
                            <div class="mt-4">
                                <form action="/search" method="get" class="flex">
                                    <input type="text" name="q" placeholder="Search (basic mode)" class="w-full p-3 rounded-l-lg border border-white focus:outline-none text-gray-800">
                                    <button type="submit" class="bg-white text-[--color-primary] font-semibold px-4 py-2 rounded-r-lg hover:bg-gray-100">Search</button>
                                </form>
                                <p class="text-xs text-white opacity-80 mt-1">JavaScript is disabled. Using basic search mode.</p>
                            </div>
                        </noscript>
                    </div>
                </div>
            </div>
        </header>
        
        <div class="bg-white border-b">
            <div class="container mx-auto px-4 py-4">
                <div class="flex flex-wrap gap-2">
                    <a href="{owl_class.iri}" class="btn btn-primary">JSON</a>
                    <a href="{owl_class.iri}/jsonld" class="btn btn-primary">JSON-LD</a>
                    <a href="{owl_class.iri}/xml" class="btn btn-primary">OWL XML</a>
                    <a href="{
        owl_class.iri
    }/markdown" class="btn btn-primary">Markdown</a>
                    <a href="/taxonomy/browse" class="btn btn-secondary">← Back to Browse</a>
                </div>
            </div>
        </div>
        
        <main class="container mx-auto px-4 py-8">
            <div class="max-w-4xl mx-auto space-y-6">
                <!-- Identification -->
                <section class="card animate-fade-in">
                    <h3 class="text-xl font-semibold mb-4 text-[--color-primary]">Identification</h3>
                    <div class="space-y-4">
                        <div>
                            <p class="text-gray-500 text-sm mb-1">IRI <button onclick="copyIRI()" class="copy-button py-1 px-2 rounded text-sm" aria-label="Copy IRI to clipboard">📋</button></p>
                            <p id="iri-value" class="truncate font-mono text-sm" title="{
        owl_class.iri
    }">{owl_class.iri}</p>
                        </div>
                        
                        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                            <div>
                                <p class="text-gray-500 text-sm mb-1">Label</p>
                                <p class="font-medium">{owl_class.label or "N/A"}</p>
                            </div>
                            
                            <div>
                                <p class="text-gray-500 text-sm mb-1">Preferred Label</p>
                                <p>{owl_class.preferred_label or "N/A"}</p>
                            </div>
                            
                            <div>
                                <p class="text-gray-500 text-sm mb-1">Identifier</p>
                                <p>{owl_class.identifier or "N/A"}</p>
                            </div>
                        </div>
                        
                        <div>
                            <p class="text-gray-500 text-sm mb-1">Alternative Labels</p>
                            <p>{", ".join(english_alternative_labels(owl_class)) or "None"}</p>
                        </div>
                    </div>
                </section>
                
                <!-- Definition and Examples -->
                <section class="card animate-fade-in">
                    <h3 class="text-xl font-semibold mb-4 text-[--color-primary]">Definition</h3>
                    <p class="text-gray-700 mb-6">{
        owl_class.definition or "No definition available."
    }</p>
                    
                    {
        f'''
                    <h4 class="text-lg font-medium mb-3 text-[--color-primary]">Examples</h4>
                    <ul class="list-disc pl-5 space-y-2 mb-4">
                        {"\n".join([f"<li>{example}</li>" for example in owl_class.examples])}
                    </ul>
                    '''
        if owl_class.examples
        else ""
    }
                </section>
                
                <!-- Class Relationships -->
                <section class="card animate-fade-in">
                    <h3 class="text-xl font-semibold mb-4 text-[--color-primary]">Class Relationships</h3>
                    
                    <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                            <p class="text-gray-500 text-sm mb-2">Sub Class Of</p>
                            <ul class="list-disc pl-5 space-y-1">
                                {
        "\n".join(
            f'''<li><a class="text-blue-500 hover:text-blue-700 hover:underline" href="{sub_class}/html">{folio_graph[sub_class].label}</a></li>'''
            for sub_class in owl_class.sub_class_of
            if folio_graph[sub_class]
        )
        or "<li>None</li>"
    }
                            </ul>
                        </div>
                        
                        <div>
                            <p class="text-gray-500 text-sm mb-2">Is Defined By</p>
                            <p>{owl_class.is_defined_by or "N/A"}</p>
                            
                            <p class="text-gray-500 text-sm mt-4 mb-2">See Also</p>
                            <p>{", ".join(owl_class.see_also) or "None"}</p>
                        </div>
                    </div>
                    
                    <div class="mt-6">
                        <p class="text-gray-500 text-sm mb-2">Parent Class Of ({
        len(owl_class.parent_class_of) if hasattr(owl_class, "parent_class_of") else 0
    })</p>
                        <div class="max-h-60 overflow-y-auto border border-gray-200 rounded p-2 bg-gray-50">
                            <ul class="list-disc pl-5 space-y-1">
                                {
        "\n".join(
            f'''<li><a class="text-blue-500 hover:text-blue-700 hover:underline" href="{parent_class}/html">{folio_graph[parent_class].label}</a></li>'''
            for parent_class in owl_class.parent_class_of
            if folio_graph[parent_class]
        )
        or "<li>None</li>"
    }
                            </ul>
                        </div>
                    </div>
                </section>
                
                <!-- Translations -->
                {
        f'''
                <section class="card animate-fade-in">
                    <h3 class="text-xl font-semibold mb-4 text-[--color-primary]">Translations</h3>
                    <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                        {
            "".join(
                [
                    f'<div class="border-b pb-2">'
                    f'<p class="text-gray-500 text-sm font-medium">{language}</p>'
                    f'<p class="mt-1">{translation}</p>'
                    f"</div>"
                    for language, translation in owl_class.translations.items()
                ]
            )
        }
                    </div>
                </section>
                '''
        if owl_class.translations
        else ""
    }
                
                <!-- Graph Visualization -->
                <section class="card animate-fade-in">
                    <h3 class="text-xl font-semibold mb-4 text-[--color-primary]">
                        Class Hierarchy Visualization
                        <span class="text-sm font-normal text-gray-500 ml-2">Interactive class hierarchy powered by Cytoscape</span>
                    </h3>
                    <div id="hierarchy-container" class="h-96 w-full border border-gray-200 rounded-lg relative">
                        <!-- Progressive enhancement: Non-JS fallback for visualization -->
                        <noscript>
                            <div class="absolute inset-0 flex items-center justify-center bg-gray-50 p-4 text-center">
                                <div>
                                    <svg class="w-12 h-12 mx-auto text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7m0 10a2 2 0 002 2h2a2 2 0 002-2V7a2 2 0 00-2-2h-2a2 2 0 00-2 2" />
                                    </svg>
                                    <h4 class="mt-2 text-lg font-medium">Interactive visualization requires JavaScript</h4>
                                    <p class="mt-1 text-sm text-gray-500">
                                        You can still navigate the class hierarchy using the text links in the "Class Relationships" section above.
                                    </p>
                                </div>
                            </div>
                        </noscript>
                    </div>
                </section>
                
                <!-- Additional Information -->
                <section class="card animate-fade-in">
                    <h3 class="text-xl font-semibold mb-4 text-[--color-primary]">Additional Information</h3>
                    
                    <div class="space-y-6">
                        <div>
                            <h4 class="text-lg font-medium mb-2 text-[--color-primary]">Metadata</h4>
                            <div class="space-y-3">
                                <div>
                                    <p class="text-gray-500 text-sm">Comment</p>
                                    <p>{owl_class.comment or "None"}</p>
                                </div>
                                <div>
                                    <p class="text-gray-500 text-sm">Description</p>
                                    <p>{owl_class.description or "None"}</p>
                                </div>
                                <div>
                                    <p class="text-gray-500 text-sm">Notes</p>
                                    <ul class="list-disc pl-5">
                                        {
        "\n".join([f"<li>{note}</li>" for note in owl_class.notes]) or "<li>None</li>"
    }
                                    </ul>
                                </div>
                            </div>
                        </div>
                        
                        <div>
                            <h4 class="text-lg font-medium mb-2 text-[--color-primary]">Editorial Information</h4>
                            <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                                <div>
                                    <p class="text-gray-500 text-sm">History Note</p>
                                    <p>{owl_class.history_note or "None"}</p>
                                </div>
                                <div>
                                    <p class="text-gray-500 text-sm">Editorial Note</p>
                                    <p>{owl_class.editorial_note or "None"}</p>
                                </div>
                                <div>
                                    <p class="text-gray-500 text-sm">Deprecated</p>
                                    <p>{str(owl_class.deprecated)}</p>
                                </div>
                            </div>
                        </div>
                    </div>
                </section>
            </div>
        </main>
        
        <footer class="bg-[--color-primary] text-white py-8 mt-8">
            <div class="container mx-auto px-4 text-center">
                <a href="https://openlegalstandard.org/" target="_blank"><img src="https://openlegalstandard.org/_astro/soli-2x1-accent.DYUFAzgH_1CFhgX.webp" alt="FOLIO Logo" class="w-16 mx-auto mt-4"></a>
                <p>The FOLIO ontology is licensed under the CC-BY 4.0 license.</p>
                <p>Any FOLIO software is licensed under the MIT license.</p>
                
                <div class="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4 max-w-3xl mx-auto">
                    <div class="text-left">
                        <h3 class="font-bold text-lg mb-2">FOLIO Resources</h3>
                        <ul class="space-y-2">
                            <li><a href="https://openlegalstandard.org/" class="text-[--color-secondary] hover:text-white transition-colors duration-200">FOLIO Official Website</a></li>
                            <li><a href="https://openlegalstandard.org/education/" class="text-[--color-secondary] hover:text-white transition-colors duration-200">FOLIO Education</a></li>
                            <li><a href="https://openlegalstandard.org/resources/folio-python-library/" class="text-[--color-secondary] hover:text-white transition-colors duration-200">FOLIO Python Library</a></li>
                            <li><a href="https://github.com/alea-institute/folio-api" class="text-[--color-secondary] hover:text-white transition-colors duration-200">FOLIO API (GitHub)</a></li>
                        </ul>
                    </div>
                    <div class="text-left">
                        <h3 class="font-bold text-lg mb-2">About FOLIO</h3>
                        <p class="text-sm mb-2">FOLIO is an open standard for legal concepts and knowledge, designed to make legal information more accessible and interoperable.</p>
                        <p class="text-sm">Learn more about how FOLIO is being used to improve legal technology and access to justice by visiting the <a href="https://openlegalstandard.org/" class="text-[--color-secondary] hover:text-white transition-colors duration-200">Open Legal Standard website</a>.</p>
                    </div>
                </div>
                
                <p class="mt-4 text-small">Copyright &copy; 2024-2025. <a href="https://aleainstitute.ai/" target="_blank">The Institute for the Advancement of Legal and Ethical AI</a>.</p>
                <p class="mt-2 text-xs">FOLIO Version: <span class="font-mono">{
        config["folio"]["branch"] if config else "2.0.0"
    }</span> | Repository: <a href="https://github.com/{
        config["folio"]["repository"] if config else "alea-institute/folio"
    }" class="text-[--color-secondary] hover:text-white transition-colors duration-200">{
        config["folio"]["repository"] if config else "alea-institute/folio"
    }</a></p>
            </div>
        </footer>
        
        <!-- Inline node and edge data first -->
        <script>
            {node_js}
            {edge_js}
        </script>
        
        <!-- Load JavaScript with proper fallbacks -->
        <script>
            // Check if static files load successfully, otherwise log error
            function loadScript(src, fallbackFn) {{
                const script = document.createElement('script');
                script.src = src;
                script.onload = function() {{ 
                    console.log('Successfully loaded: ' + src);
                }};
                script.onerror = function() {{
                    console.error('Failed to load: ' + src);
                    if (fallbackFn) fallbackFn();
                }};
                document.head.appendChild(script);
                return script; // Return the script element for chaining
            }}
            
            // Setup Cytoscape functionality with fallback
            function initCytoscapeGraph() {{
                if (typeof setupCytoscapeGraph === 'function') {{
                    console.log('Using external setupCytoscapeGraph');
                    setupCytoscapeGraph("hierarchy-container", nodes, edges);
                }} else {{
                    console.error('setupCytoscapeGraph not found, using fallback');
                    
                    // Minimal fallback for visualization
                    const container = document.getElementById('hierarchy-container');
                    if (container) {{
                        container.innerHTML = '<div class="p-4 text-center"><p class="text-lg font-medium text-gray-700">Interactive visualization unavailable.</p><p class="text-sm text-gray-500">Use the text links in the "Class Relationships" section to navigate.</p></div>';
                    }}
                }}
            }}
            
            // Load scripts with proper dependencies
            document.addEventListener('DOMContentLoaded', function() {{
                // First, set up copy IRI functionality
                loadScript('/static/js/copy_iri.js', function() {{
                    // Fallback for copy_iri.js
                    window.copyIRI = function() {{
                        const iriElement = document.getElementById('iri-value');
                        if (iriElement) {{
                            const iri = iriElement.getAttribute('title') || iriElement.textContent;
                            navigator.clipboard.writeText(iri).then(() => {{
                                alert('IRI copied to clipboard');
                            }}).catch(err => {{ console.error('Failed to copy', err); }});
                        }}
                    }};
                }});
                
                // Next, load search functionality
                loadScript('/static/js/typeahead_search.js');
                
                // Finally, load and initialize the graph visualization
                const cytoscapeScript = loadScript('/static/js/cytoscape_graph.js');
                
                // Initialize graph when the script is loaded or after a timeout
                cytoscapeScript.onload = function() {{
                    setTimeout(initCytoscapeGraph, 100); // Small delay to ensure script is processed
                }};
                
                // Fallback if script loading takes too long
                setTimeout(function() {{
                    initCytoscapeGraph();
                }}, 2000);
            }});
            
            // Also define global setupCytoscapeGraph as a fallback
            window.setupCytoscapeGraph = window.setupCytoscapeGraph || function(containerId, nodes, edges) {{
                console.log('Using fallback setupCytoscapeGraph implementation');
                const container = document.getElementById(containerId);
                if (container) {{
                    container.innerHTML = '<div class="p-4 text-center"><p class="text-lg font-medium text-gray-700">Interactive visualization unavailable.</p><p class="text-sm text-gray-500">Use the text links in the "Class Relationships" section to navigate.</p></div>';
                }}
            }};
        </script>
    </body>
</html>
""".strip()
