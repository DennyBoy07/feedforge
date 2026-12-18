"""Ready-made template library: 6 designs as plain JSON-serialisable dicts.

Designs are our own clean-room layouts (positions/colours chosen here),
not copies of any vendor's templates. Coordinates are in design space
(1080x1080 by default); the renderer scales them to the output size.
"""

import copy
import json


def _el(type_, field, x, y, w, h, font_size, color, condition=None):
    return {
        "type": type_,
        "field": field,
        "x": x,
        "y": y,
        "w": w,
        "h": h,
        "font_size": font_size,
        "color": color,
        "condition": condition,
    }


def _base(name, category, background, accent, text_color, elements):
    return {
        "name": name,
        "category": category,
        "size": [1080, 1080],
        "background": background,
        "accent": accent,
        "text_color": text_color,
        "elements": elements,
    }


SALE_BADGE = _el(
    "badge", "sale_price", 760, 60, 260, 90, 44, "#E94560",
    condition={"field": "sale_price", "op": "exists"},
)

TEMPLATES = {
    "electronics": _base("electronics", "electronics", "#0F172A", "#38BDF8", "#F8FAFC", [
        _el("product_image", "image_link", 90, 90, 900, 560, 0, "#0F172A"),
        _el("title", "title", 90, 690, 900, 110, 44, "#F8FAFC"),
        _el("price", "price", 90, 830, 400, 80, 56, "#38BDF8"),
        _el("badge", "sale_price", 760, 60, 260, 90, 44, "#E94560",
             condition={"field": "sale_price", "op": "exists"}),
        _el("brand", "brand", 90, 950, 500, 50, 30, "#94A3B8"),
        _el("delivery", "delivery_info", 600, 950, 390, 50, 26, "#94A3B8"),
    ]),
    "fashion": _base("fashion", "fashion", "#FFF5F7", "#DB2777", "#1F2937", [
        _el("product_image", "image_link", 140, 70, 800, 620, 0, "#FFF5F7"),
        _el("brand", "brand", 90, 720, 900, 50, 34, "#DB2777"),
        _el("title", "title", 90, 780, 900, 100, 42, "#1F2937"),
        _el("price", "price", 90, 900, 400, 80, 54, "#DB2777"),
        _el("badge", "sale_price", 700, 70, 300, 90, 40, "#DB2777",
             condition={"field": "sale_price", "op": "exists"}),
        _el("delivery", "delivery_info", 90, 990, 900, 40, 26, "#6B7280"),
    ]),
    "food": _base("food", "food", "#FFFBEB", "#EA580C", "#292524", [
        _el("product_image", "image_link", 90, 80, 900, 580, 0, "#FFFBEB"),
        _el("title", "title", 90, 700, 900, 110, 46, "#292524"),
        _el("price", "price", 90, 840, 420, 80, 58, "#EA580C"),
        _el("badge", "sale_price", 740, 60, 280, 90, 42, "#EA580C",
             condition={"field": "sale_price", "op": "exists"}),
        _el("brand", "brand", 90, 950, 500, 50, 30, "#78716C"),
        _el("delivery", "delivery_info", 600, 950, 390, 50, 26, "#78716C"),
    ]),
    "beauty": _base("beauty", "beauty", "#FDF2F8", "#BE185D", "#1F2937", [
        _el("product_image", "image_link", 190, 70, 700, 600, 0, "#FDF2F8"),
        _el("title", "title", 90, 710, 900, 100, 44, "#1F2937"),
        _el("brand", "brand", 90, 820, 900, 44, 30, "#BE185D"),
        _el("price", "price", 90, 880, 420, 80, 56, "#BE185D"),
        _el("badge", "sale_price", 720, 70, 280, 90, 42, "#BE185D",
             condition={"field": "sale_price", "op": "exists"}),
        _el("delivery", "delivery_info", 90, 990, 900, 40, 26, "#6B7280"),
    ]),
    "tools": _base("tools", "tools", "#111827", "#F59E0B", "#F9FAFB", [
        _el("product_image", "image_link", 90, 90, 900, 540, 0, "#111827"),
        _el("title", "title", 90, 670, 900, 120, 44, "#F9FAFB"),
        _el("price", "price", 90, 820, 420, 80, 58, "#F59E0B"),
        _el("badge", "sale_price", 740, 60, 280, 90, 42, "#F59E0B",
             condition={"field": "sale_price", "op": "exists"}),
        _el("brand", "brand", 90, 940, 500, 50, 30, "#9CA3AF"),
        _el("delivery", "delivery_info", 600, 940, 390, 50, 26, "#9CA3AF"),
    ]),
    "generic": _base("generic", "generic", "#FFFFFF", "#2563EB", "#111827", [
        _el("product_image", "image_link", 90, 90, 900, 560, 0, "#FFFFFF"),
        _el("title", "title", 90, 690, 900, 110, 44, "#111827"),
        _el("price", "price", 90, 830, 420, 80, 56, "#2563EB"),
        _el("badge", "sale_price", 760, 60, 260, 90, 44, "#DC2626",
             condition={"field": "sale_price", "op": "exists"}),
        _el("brand", "brand", 90, 950, 500, 50, 30, "#6B7280"),
        _el("delivery", "delivery_info", 600, 950, 390, 50, 26, "#6B7280"),
    ]),
}


def list_templates():
    """Return the names of all built-in templates."""
    return sorted(TEMPLATES.keys())


def get_template(name):
    """Return a deep copy of the named template. Raises KeyError if unknown."""
    if name not in TEMPLATES:
        raise KeyError(f"Unknown template: {name!r}. Available: {list_templates()}")
    return copy.deepcopy(TEMPLATES[name])


def load_design(path):
    """Load a design dict from a JSON file."""
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def save_design(design, path):
    """Save a design dict as JSON to ``path``."""
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(design, handle, indent=2, ensure_ascii=False)
    return path


def validate_design(design):
    """Validate a design dict. Returns a list of error strings (empty = valid)."""
    errors = []
    if not isinstance(design, dict):
        return ["design must be a dict"]
    for key in ("name", "category", "size", "background", "elements"):
        if key not in design:
            errors.append(f"missing key: {key}")
    size = design.get("size")
    if size is not None:
        if (not isinstance(size, (list, tuple)) or len(size) != 2
                or not all(isinstance(v, (int, float)) and v > 0 for v in size)):
            errors.append("size must be [width, height] of positive numbers")
    elements = design.get("elements")
    if elements is not None:
        if not isinstance(elements, list):
            errors.append("elements must be a list")
        else:
            allowed = {"product_image", "title", "price", "badge", "brand", "delivery"}
            for i, el in enumerate(elements):
                if not isinstance(el, dict):
                    errors.append(f"element {i} must be a dict")
                    continue
                if el.get("type") not in allowed:
                    errors.append(f"element {i}: unknown type {el.get('type')!r}")
                for coord in ("x", "y", "w", "h"):
                    if coord in el and not isinstance(el[coord], (int, float)):
                        errors.append(f"element {i}: {coord} must be a number")
                if "font_size" in el and not isinstance(el["font_size"], (int, float)):
                    errors.append(f"element {i}: font_size must be a number")
    return errors
