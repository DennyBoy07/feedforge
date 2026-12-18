"""Feed-field mapping: fill design elements with values from a product."""

import copy


def map_field(product, field):
    """Return the product's value for a feed field (None when absent)."""
    if not product or field is None:
        return None
    return product.get(field)


def apply_mapping(design, mapping, product):
    """Return a copy of ``design`` with each mapped element's "value" filled.

    ``mapping`` maps an element index (int) or element name/type (str) to a
    feed field name. Elements matched by name match on their "type" first,
    then on a "name" key if present.
    """
    result = copy.deepcopy(design)
    elements = result.get("elements", [])
    for key, field in (mapping or {}).items():
        value = map_field(product, field)
        if isinstance(key, int):
            if 0 <= key < len(elements):
                elements[key]["value"] = value
        else:
            for element in elements:
                if element.get("name") == key or element.get("type") == key:
                    element["value"] = value
    return result
