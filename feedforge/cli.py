"""FeedForge command-line interface.

Subcommands (all wired to the real package modules, imported lazily so
a missing sibling module produces a clean error instead of a crash):

    feedforge render   --feed F --design D --brand-kit K --out DIR [--size S] [--channel C]
    feedforge demo     [--out DIR]
    feedforge export   --feed F --images DIR|MAP --out FILE [--channel C]
    feedforge ads      --feed F --out FILE
    feedforge keywords --feed F
    feedforge labels   --feed F [--performance FILE]
    feedforge preview  --images DIR --out FILE
    feedforge templates
    feedforge version

Missing input files exit with code 2 and a one-line error, never a
traceback.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__


def _fail(message, code=2):
    print(f"feedforge: error: {message}", file=sys.stderr)
    return code


def _load_feed(path):
    from .feed import parse_feed

    if not os.path.exists(path):
        raise FileNotFoundError(f"feed file not found: {path}")
    return parse_feed(path)


def _load_json(path, what="JSON file"):
    if not os.path.exists(path):
        raise FileNotFoundError(f"{what} not found: {path}")
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _write_json(data, path):
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
    return path


# ---------------------------------------------------------------- render

def cmd_render(args):
    from .renderer import SIZES, render_creative
    from .templates import get_template, load_design

    products = _load_feed(args.feed)

    if os.path.exists(args.design):
        design = load_design(args.design)
    else:
        design = get_template(args.design)

    brand_kit = None
    if args.brand_kit:
        from .brandkit import BrandKit

        kit_data = _load_json(args.brand_kit, "brand kit")
        brand_kit = BrandKit.from_dict(kit_data) if isinstance(kit_data, dict) else kit_data

    size = SIZES.get(args.size, (1080, 1080)) if args.size else (1080, 1080)
    os.makedirs(args.out, exist_ok=True)
    rendered = []
    for product in products:
        pid = str(product.get("id") or "product").replace("/", "_")
        output_path = os.path.join(args.out, f"{pid}.png")
        render_creative(product, design, brand_kit=brand_kit,
                        size=size, output_path=output_path)
        rendered.append(output_path)
    print(f"Rendered {len(rendered)} creative(s) to {args.out}")
    return 0


# ------------------------------------------------------------------ demo

def cmd_demo(args):
    from .demo import run_demo

    result = run_demo(output_dir=args.out)
    count = result.get("products", 0)
    print(f"Demo ready in {args.out}: {count} product(s), "
          f"{len(result.get('images', []))} image(s)")
    return 0


# ---------------------------------------------------------------- export

def cmd_export(args):
    from .export import write_enriched_feed

    products = _load_feed(args.feed)

    if os.path.isdir(args.images):
        image_map = {}
        for name in sorted(os.listdir(args.images)):
            stem, _ext = os.path.splitext(name)
            image_map[stem] = os.path.join(args.images, name)
    else:
        image_map = _load_json(args.images, "image map")
        if not isinstance(image_map, dict):
            raise ValueError(f"image map {args.images!r} is not a JSON object.")

    path = write_enriched_feed(products, image_map, args.out, args.channel)
    print(f"Wrote enriched feed to {path}")
    return 0


# ------------------------------------------------------------------- ads

def cmd_ads(args):
    from .google_ads import detect_errors, generate_campaign

    products = _load_feed(args.feed)
    campaign = generate_campaign(products)
    errors = detect_errors(products)
    report = {"campaigns": campaign["campaigns"], "errors": errors}
    _write_json(report, args.out)
    print(f"Wrote {len(campaign['campaigns'])} campaign(s) and "
          f"{len(errors)} error(s) to {args.out}")
    return 0


def cmd_keywords(args):
    from .google_ads import generate_keywords

    products = _load_feed(args.feed)
    for product in products:
        keywords = generate_keywords(product)
        print(f"{product.get('id')}: {', '.join(keywords)}")
    return 0


def cmd_labels(args):
    from .labels import label_products

    products = _load_feed(args.feed)
    performance = None
    if args.performance:
        performance = _load_json(args.performance, "performance file")
    for entry in label_products(products, performance):
        labels = ", ".join(entry["labels"]) or "(none)"
        print(f"{entry['product_id']}: {labels}")
    return 0


# --------------------------------------------------------------- preview

def cmd_preview(args):
    from .preview import build_gallery

    if not os.path.isdir(args.images):
        raise FileNotFoundError(f"images directory not found: {args.images}")
    exts = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
    images = [
        os.path.join(args.images, name)
        for name in sorted(os.listdir(args.images))
        if os.path.splitext(name)[1].lower() in exts
    ]
    if not images:
        raise ValueError(f"no images found in {args.images}")
    path = build_gallery(images, args.out)
    print(f"Wrote gallery ({len(images)} image(s)) to {path}")
    return 0


def cmd_templates(args):
    from .templates import list_templates

    for name in list_templates():
        print(name)
    return 0


def cmd_version(args):
    print(f"feedforge {__version__}")
    return 0


# ------------------------------------------------------------------ parser

def build_parser():
    parser = argparse.ArgumentParser(
        prog="feedforge",
        description="FeedForge — free clean-room clone of G-MOS Creatives.",
    )
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    p = sub.add_parser("render", help="Render creatives for every product in a feed.")
    p.add_argument("--feed", required=True, help="Feed file (CSV/XML/JSON).")
    p.add_argument("--design", required=True, help="Template name or design JSON path.")
    p.add_argument("--brand-kit", default=None, help="Brand kit JSON file.")
    p.add_argument("--out", required=True, help="Output directory for images.")
    p.add_argument("--size", default="square",
                   choices=["square", "landscape", "story", "feed", "portrait"],
                   help="Creative size preset.")
    p.add_argument("--channel", default=None, help="Channel preset name.")
    p.set_defaults(func=cmd_render)

    p = sub.add_parser("demo", help="Run the offline demo.")
    p.add_argument("--out", default="demo-output", help="Demo output directory.")
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("export", help="Write an enriched feed with creative images.")
    p.add_argument("--feed", required=True, help="Feed file (CSV/XML/JSON).")
    p.add_argument("--images", required=True,
                   help="Directory of images, or a JSON {product_id: image} map.")
    p.add_argument("--out", required=True, help="Output enriched feed path.")
    p.add_argument("--channel", default="meta", help="Channel preset.")
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("ads", help="Generate Google Ads (keywords + RSA) from a feed.")
    p.add_argument("--feed", required=True, help="Feed file (CSV/XML/JSON).")
    p.add_argument("--out", required=True, help="Output ads JSON path.")
    p.set_defaults(func=cmd_ads)

    p = sub.add_parser("keywords", help="Print generated keywords per product.")
    p.add_argument("--feed", required=True, help="Feed file (CSV/XML/JSON).")
    p.set_defaults(func=cmd_keywords)

    p = sub.add_parser("labels", help="Print product labels (incl. zombie SKUs).")
    p.add_argument("--feed", required=True, help="Feed file (CSV/XML/JSON).")
    p.add_argument("--performance", default=None,
                   help="Optional performance JSON {product_id: {clicks, impressions, conversions}}.")
    p.set_defaults(func=cmd_labels)

    p = sub.add_parser("preview", help="Build an HTML gallery of creative images.")
    p.add_argument("--images", required=True, help="Directory of images.")
    p.add_argument("--out", required=True, help="Output gallery HTML path.")
    p.set_defaults(func=cmd_preview)

    p = sub.add_parser("templates", help="List available templates.")
    p.set_defaults(func=cmd_templates)

    p = sub.add_parser("version", help="Print the FeedForge version.")
    p.set_defaults(func=cmd_version)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 0
    try:
        return args.func(args)
    except FileNotFoundError as exc:
        return _fail(str(exc))
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        return _fail(str(exc))
    except ImportError as exc:
        return _fail(f"required module is not available yet: {exc}")
    except OSError as exc:
        return _fail(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
