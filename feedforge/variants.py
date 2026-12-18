"""Creative variants: seasonal campaigns, promotions and A/B tests."""

import copy

from .renderer import render_creative

SEASONAL = {
    "christmas": {"badge_text": "CHRISTMAS SALE", "accent": "#C0392B"},
    "black-friday": {"badge_text": "BLACK FRIDAY", "accent": "#000000"},
    "summer-sale": {"badge_text": "SUMMER SALE", "accent": "#F59E0B"},
}


def _apply_variant(design, variant):
    """Return a copy of ``design`` tweaked by one variant definition."""
    result = copy.deepcopy(design)
    if variant.get("accent"):
        result["accent"] = variant["accent"]
    if variant.get("background"):
        result["background"] = variant["background"]
    for element in result.get("elements", []):
        if variant.get("title_suffix") and element.get("type") == "title":
            element["title_suffix"] = variant["title_suffix"]
        if variant.get("badge_text") and element.get("type") == "badge":
            element["badge_text"] = variant["badge_text"]
    return result


def make_variants(product, design, brand_kit, variant_defs):
    """Render one image per variant definition.

    Each def may set ``name``, ``badge_text``, ``accent``, ``background``
    and ``title_suffix``. Returns a list of (name, PIL Image).
    """
    results = []
    for variant in variant_defs or []:
        name = variant.get("name", "variant")
        tweaked = _apply_variant(design, variant)
        image = render_creative(product, tweaked, brand_kit=brand_kit)
        if variant.get("title_suffix"):
            # Re-render with the suffixed title baked into the product copy.
            product_copy = dict(product)
            title = product_copy.get("title") or ""
            product_copy["title"] = f"{title}{variant['title_suffix']}"
            image = render_creative(product_copy, tweaked, brand_kit=brand_kit)
        if variant.get("badge_text"):
            # Overlay the campaign badge text on top of the rendered image.
            from PIL import ImageDraw
            from .renderer import _font, _hex_to_rgb
            draw = ImageDraw.Draw(image)
            label = variant["badge_text"]
            font = _font(40, bold=True)
            bbox = draw.textbbox((0, 0), label, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            accent = _hex_to_rgb(variant.get("accent") or "#000000")
            draw.rounded_rectangle([30, 30, 30 + tw + 40, 30 + th + 30],
                                   radius=16, fill=accent)
            draw.text((50, 45), label, font=font, fill=(255, 255, 255))
        results.append((name, image))
    return results


def seasonal_variant(product, design, brand_kit, season):
    """Render the seasonal variant for "christmas", "black-friday" or "summer-sale".

    Returns (name, PIL Image). Raises ValueError for an unknown season.
    """
    key = (season or "").lower().replace(" ", "-")
    if key not in SEASONAL:
        raise ValueError(f"Unknown season: {season!r}. Choose from {sorted(SEASONAL)}")
    variant = dict(SEASONAL[key], name=key)
    return make_variants(product, design, brand_kit, [variant])[0]
