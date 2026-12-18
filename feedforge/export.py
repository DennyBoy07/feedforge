"""Enriched-feed export: an XML feed with rendered image URLs (RSS 2.0, g: namespace)."""

import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

_NS = "http://base.google.com/ns/1.0"


def _item_xml(product, image_url):
    """One <item> block with original fields + the rendered image link."""
    def tag(name, value):
        if value is None or str(value).strip() == "":
            return ""
        return f"    <g:{name}>{escape(str(value))}</g:{name}>\n"

    fields = [
        ("id", product.get("id")),
        ("title", product.get("title")),
        ("description", product.get("description")),
        ("link", product.get("link")),
        ("image_link", image_url or product.get("image_link")),
        ("brand", product.get("brand")),
        ("product_type", product.get("category")),
        ("availability", product.get("availability")),
        ("condition", product.get("condition")),
        ("gtin", product.get("gtin")),
        ("mpn", product.get("mpn")),
    ]
    price = product.get("price")
    if price is not None:
        fields.append(("price", f"{float(price):.2f} {product.get('currency') or 'USD'}"))
    sale = product.get("sale_price")
    if sale is not None:
        fields.append(("sale_price", f"{float(sale):.2f} {product.get('currency') or 'USD'}"))
    if product.get("stock") is not None:
        fields.append(("stock", product.get("stock")))

    body = "".join(tag(name, value) for name, value in fields)
    return f"  <item>\n{body}  </item>\n"


def build_enriched_feed(products, image_map, channel="meta"):
    """Build an enriched-feed XML string.

    ``image_map`` maps product id -> rendered image URL/path. ``channel``
    is recorded in the channel title (per-channel presets live in channels.py).
    """
    items = "".join(
        _item_xml(p, (image_map or {}).get(p.get("id"))) for p in products or []
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<rss version="2.0" xmlns:g="{_NS}">\n'
        " <channel>\n"
        f"  <title>FeedForge enriched feed — {escape(str(channel))}</title>\n"
        "  <link>https://example.com</link>\n"
        "  <description>Product feed with rendered creative images.</description>\n"
        f"{items}"
        " </channel>\n"
        "</rss>\n"
    )


def write_enriched_feed(products, image_map, path, channel="meta"):
    """Write the enriched feed XML to ``path`` and return the path."""
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(build_enriched_feed(products, image_map, channel))
    return path
