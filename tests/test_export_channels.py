"""Enriched-feed export + channel/funnel preset tests.

Covers original features:
- C10 XML image feed output (enriched feed with finished images)
- C11 multi-channel publish (Meta, TikTok, Pinterest, Snapchat, Reddit,
      ChatGPT, Bing Ads, Klaviyo, email)
- C13 funnel-wide use (PPC, paid social, retargeting, email, retention)
- C14 one design reused across channels (same design, multiple sizes)
"""

import xml.etree.ElementTree as ET

import pytest

from feedforge.channels import (
    CHANNEL_PRESETS,
    FUNNEL_PRESETS,
    preset_for,
    sizes_for,
)
from feedforge.export import build_enriched_feed, write_enriched_feed

from helpers import make_product

PRODUCTS = [
    make_product(),
    make_product(id="SKU-2", title="Denim Jacket", price=89.50,
                 sale_price=None, brand="UrbanThread",
                 category="Fashion > Jackets"),
]
IMAGE_MAP = {"SKU-1": "https://cdn.example.com/creatives/SKU-1.png"}


# ---------------------------------------------------------------- export C10

def test_build_enriched_feed_parses_as_xml():
    xml = build_enriched_feed(PRODUCTS, IMAGE_MAP, channel="meta")
    root = ET.fromstring(xml)
    assert root.tag == "rss"
    items = list(root.iter("item"))
    assert len(items) == 2


def test_build_enriched_feed_contains_rendered_image_links():
    xml = build_enriched_feed(PRODUCTS, IMAGE_MAP, channel="meta")
    assert IMAGE_MAP["SKU-1"] in xml
    # Product without an entry in the map keeps its original image_link.
    assert PRODUCTS[1]["image_link"] in xml
    assert "meta" in xml.lower()  # channel is recorded in the feed


def test_build_enriched_feed_includes_price_and_sale():
    xml = build_enriched_feed(PRODUCTS, IMAGE_MAP, channel="tiktok")
    assert "129.99 USD" in xml
    assert "89.99 USD" in xml
    assert "tiktok" in xml.lower()


def test_build_enriched_feed_escapes_special_chars():
    product = make_product(title="Fish & Chips <Deluxe>", description="A & B")
    xml = build_enriched_feed([product], {}, channel="meta")
    ET.fromstring(xml)  # must still parse
    assert "&amp;" in xml


def test_write_enriched_feed_round_trip(tmp_path):
    path = tmp_path / "enriched.xml"
    returned = write_enriched_feed(PRODUCTS, IMAGE_MAP, str(path),
                                   channel="pinterest")
    assert returned == str(path)
    assert path.exists()
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    assert len(list(root.iter("item"))) == 2


# -------------------------------------------------------------- channels C11

def test_all_nine_channel_presets_exist():
    expected = {"meta", "tiktok", "pinterest", "snapchat", "reddit",
                "chatgpt", "bing", "klaviyo", "email"}
    assert set(CHANNEL_PRESETS) == expected
    for name, preset in CHANNEL_PRESETS.items():
        assert preset["sizes"], f"{name} has no sizes"
        assert all(
            isinstance(size, tuple) and len(size) == 2
            and size[0] > 0 and size[1] > 0
            for size in preset["sizes"]
        ), f"{name} sizes malformed"
        assert preset["format"] in ("png", "jpg")


def test_preset_for_case_insensitive_and_unknown():
    assert preset_for("Meta")["name"] == "Meta"
    assert preset_for("TIKTOK")["name"] == "TikTok"
    assert sizes_for("meta") == CHANNEL_PRESETS["meta"]["sizes"]
    with pytest.raises(KeyError):
        preset_for("myspace")


def test_channel_sizes_are_sensible():
    assert (1080, 1080) in sizes_for("meta")      # square feed
    assert (1080, 1920) in sizes_for("tiktok")    # vertical story
    assert (1200, 628) in sizes_for("bing")       # landscape ad


# ---------------------------------------------------------------- funnel C13

def test_all_five_funnel_presets_exist():
    expected = {"ppc", "paid_social", "retargeting", "email", "retention"}
    assert set(FUNNEL_PRESETS) == expected
    for name, preset in FUNNEL_PRESETS.items():
        assert preset["channels"], f"{name} has no channels"
        assert preset["sizes"], f"{name} has no sizes"
        # Every funnel channel must be a real channel preset.
        for channel in preset["channels"]:
            assert channel in CHANNEL_PRESETS, (
                f"funnel {name} references unknown channel {channel}")
