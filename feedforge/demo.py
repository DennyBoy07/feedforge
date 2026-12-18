"""Offline demo: load the sample feed, render creatives, export the
enriched feed and build an HTML gallery (via preview.build_gallery when
that module exists — it is optional and imported lazily).
"""

import os

from .brandkit import BrandKit, DEFAULT_KIT
from .export import write_enriched_feed
from .feed import parse_feed
from .renderer import render_creative, SIZES
from .templates import get_template

_HERE = os.path.dirname(os.path.abspath(__file__))
_SAMPLE_FEED = os.path.join(_HERE, "..", "examples", "sample_feed.csv")


def run_demo(output_dir="demo-output"):
    """Run the offline demo. Returns a summary dict."""
    os.makedirs(output_dir, exist_ok=True)
    products = parse_feed(_SAMPLE_FEED)
    kit = DEFAULT_KIT
    images = []
    image_map = {}

    for product in products[:4]:
        design = get_template("generic")
        category = (product.get("category") or "").lower()
        for name in ("electronics", "fashion", "food", "beauty", "tools"):
            if name in category:
                design = get_template(name)
                break
        for size_name in ("square", "landscape"):
            size = SIZES[size_name]
            path = os.path.join(
                output_dir, f"{product.get('id')}_{size_name}.png")
            render_creative(product, design, brand_kit=kit, size=size,
                            output_path=path)
            images.append(path)
            image_map[product.get("id")] = path

    feed_xml = write_enriched_feed(
        products, image_map,
        os.path.join(output_dir, "enriched_feed.xml"), channel="meta")

    gallery = None
    try:
        from .preview import build_gallery  # optional module (other agent)
        gallery = build_gallery(images, os.path.join(output_dir, "gallery.html"))
    except Exception:
        # No preview module yet — fall back to a minimal gallery.
        gallery_path = os.path.join(output_dir, "gallery.html")
        cards = "".join(
            f'<figure><img src="{os.path.basename(p)}" width="300">'
            f"<figcaption>{os.path.basename(p)}</figcaption></figure>"
            for p in images)
        with open(gallery_path, "w", encoding="utf-8") as handle:
            handle.write(
                "<!doctype html><html><head><meta charset='utf-8'>"
                "<title>FeedForge demo gallery</title></head><body>"
                "<h1>FeedForge demo gallery</h1>" + cards + "</body></html>")
        gallery = gallery_path

    summary = {
        "products": len(products),
        "images": images,
        "feed_xml": feed_xml,
        "gallery": gallery,
    }
    return summary


if __name__ == "__main__":
    import json

    result = run_demo()
    print(f"FeedForge demo: {result['products']} products, "
          f"{len(result['images'])} creatives rendered.")
    print(f"Enriched feed: {result['feed_xml']}")
    print(f"Gallery: {result['gallery']}")
    print(json.dumps(result, indent=2))
