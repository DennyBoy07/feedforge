"""Demo + CLI + preview-gallery tests (offline).

Covers original features:
- C8  large catalogs (demo renders a whole sample feed in one run)
- C10 XML image feed output (demo writes enriched_feed.xml)
- C11 multi-channel publish (CLI render/export accept a channel preset)
- CLI entry points for every subcommand:
  render / demo / export / ads / keywords / labels / preview /
  templates / version

All runs use tmp dirs and the bundled examples feed (or inline CSV).
"""

import json
import os
import xml.etree.ElementTree as ET

import pytest
from PIL import Image

from feedforge.cli import main
from feedforge.demo import run_demo
from feedforge.preview import build_gallery
from feedforge.renderer import SIZES
from feedforge.templates import get_template

from helpers import EXAMPLES_CSV, SAMPLE_CSV


def _sample_feed(tmp_path):
    path = tmp_path / "feed.csv"
    if os.path.exists(EXAMPLES_CSV):
        import shutil

        shutil.copy(EXAMPLES_CSV, path)
    else:
        path.write_text(SAMPLE_CSV, encoding="utf-8")
    return str(path)


# ------------------------------------------------------------------- demo

def test_run_demo_offline(tmp_path):
    out = tmp_path / "demo"
    result = run_demo(output_dir=str(out))
    assert set(result) >= {"products", "images", "feed_xml"}
    products = result["products"]
    count = products if isinstance(products, int) else len(products)
    assert count >= 4
    images = result["images"]
    assert len(images) >= 4
    for path in images:
        assert os.path.exists(path)
        with Image.open(path) as image:
            assert image.size in SIZES.values()
            assert image.format == "PNG"
    # The enriched feed is written and parses as XML.
    assert os.path.exists(result["feed_xml"])
    root = ET.fromstring(open(result["feed_xml"], encoding="utf-8").read())
    assert len(list(root.iter("item"))) >= 4
    # A gallery HTML page is produced too.
    assert os.path.exists(result["gallery"])
    assert "html" in open(result["gallery"], encoding="utf-8").read().lower()


def test_run_demo_png_dimensions(tmp_path):
    result = run_demo(output_dir=str(tmp_path / "demo2"))
    sizes = set()
    for path in result["images"]:
        with Image.open(path) as image:
            sizes.add(image.size)
    # Demo renders square + landscape for each product.
    assert (1080, 1080) in sizes
    assert (1200, 628) in sizes


# ---------------------------------------------------------------- preview

def test_build_gallery(tmp_path):
    from feedforge.renderer import render_creative

    images = []
    for i, template in enumerate(("generic", "fashion")):
        path = tmp_path / f"creative-{i}.png"
        render_creative(
            {"id": f"P{i}", "title": "Test Product", "price": 10.0,
             "currency": "USD", "brand": "Test",
             "image_link": "http://127.0.0.1:1/x.jpg"},
            get_template(template), output_path=str(path))
        images.append(str(path))
    out = tmp_path / "gallery.html"
    returned = build_gallery(images, str(out), title="Test Gallery")
    assert returned == str(out)
    html = out.read_text(encoding="utf-8")
    assert "Test Gallery" in html
    assert "creative-0.png" in html and "creative-1.png" in html
    assert "<img" in html


# --------------------------------------------------------------------- CLI

def test_cli_templates_and_version(capsys):
    assert main(["templates"]) == 0
    assert "electronics" in capsys.readouterr().out
    assert main(["version"]) == 0
    assert "feedforge" in capsys.readouterr().out


def test_cli_no_args_prints_help(capsys):
    assert main([]) == 0
    assert "render" in capsys.readouterr().out


def test_cli_ads_on_sample_feed(tmp_path):
    feed = _sample_feed(tmp_path)
    out = tmp_path / "ads.json"
    assert main(["ads", "--feed", feed, "--out", str(out)]) == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert "campaigns" in report and "errors" in report
    assert len(report["campaigns"]) >= 2
    first = report["campaigns"][0]
    assert first["rsa"]["headlines"]
    assert all(len(h) <= 30 for h in first["rsa"]["headlines"])


def test_cli_keywords_and_labels(tmp_path, capsys):
    feed = _sample_feed(tmp_path)
    assert main(["keywords", "--feed", feed]) == 0
    out = capsys.readouterr().out
    assert "headphones" in out.lower()
    assert main(["labels", "--feed", feed]) == 0
    out = capsys.readouterr().out
    assert "ELEC-001" in out


def test_cli_render_demo_export_preview(tmp_path):
    feed = _sample_feed(tmp_path)
    rendered = tmp_path / "rendered"
    assert main(["render", "--feed", feed, "--design", "generic",
                 "--out", str(rendered)]) == 0
    pngs = [name for name in os.listdir(rendered) if name.endswith(".png")]
    assert len(pngs) >= 2
    with Image.open(os.path.join(rendered, pngs[0])) as image:
        assert image.size == (1080, 1080)

    demo_out = tmp_path / "demo-out"
    assert main(["demo", "--out", str(demo_out)]) == 0
    assert (demo_out / "enriched_feed.xml").exists()

    enriched = tmp_path / "enriched.xml"
    assert main(["export", "--feed", feed, "--images", str(rendered),
                 "--out", str(enriched), "--channel", "meta"]) == 0
    root = ET.fromstring(enriched.read_text(encoding="utf-8"))
    assert len(list(root.iter("item"))) >= 2

    gallery = tmp_path / "gallery.html"
    assert main(["preview", "--images", str(rendered),
                 "--out", str(gallery)]) == 0
    assert gallery.exists()


def test_cli_missing_feed_exits_2(capsys):
    assert main(["ads", "--feed", "/nope/missing.csv",
                 "--out", "/tmp/out.json"]) == 2
    assert "error" in capsys.readouterr().err.lower()
