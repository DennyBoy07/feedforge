"""Feed parsing tests.

Covers original feature C1: connect a product feed (CSV / XML / JSON,
file or URL; Google Shopping fields).
"""

import os

import pytest

from feedforge.feed import parse_feed, parse_feed_text

from helpers import (
    EXAMPLES_CSV,
    EXAMPLES_XML,
    SAMPLE_CSV,
    SAMPLE_JSON,
    SAMPLE_XML,
)


def test_parse_csv_text():
    products = parse_feed_text(SAMPLE_CSV, fmt="csv")
    assert len(products) == 2
    first, second = products
    assert first["id"] == "SKU-1"
    assert first["title"] == "Wireless Headphones"
    assert first["price"] == pytest.approx(129.99)
    assert isinstance(first["price"], float)
    assert first["sale_price"] == pytest.approx(89.99)
    assert first["currency"] == "USD"
    assert first["brand"] == "SoundWave"
    assert first["category"] == "Electronics > Audio"
    assert first["stock"] == 42
    assert first["gtin"] == "850012345678"
    # No sale price on the second product.
    assert second["sale_price"] is None
    assert second["price"] == pytest.approx(89.50)


def test_parse_csv_auto_detect():
    # No explicit fmt: CSV is the fallback for non-JSON/XML text.
    products = parse_feed_text(SAMPLE_CSV)
    assert len(products) == 2
    assert products[0]["id"] == "SKU-1"


def test_parse_xml_rss_google_namespace():
    products = parse_feed_text(SAMPLE_XML, fmt="xml")
    assert len(products) == 2
    first = products[0]
    assert first["id"] == "SKU-1"
    assert first["title"] == "Wireless Headphones"
    assert first["price"] == pytest.approx(129.99)
    assert first["sale_price"] == pytest.approx(89.99)
    assert first["currency"] == "USD"
    # g:product_type is aliased to the canonical "category" field.
    assert first["category"] == "Electronics > Audio"
    assert first["gtin"] == "850012345678"
    assert products[1]["sale_price"] is None


def test_parse_json_object_and_bare_list():
    products = parse_feed_text(SAMPLE_JSON, fmt="json")
    assert len(products) == 2
    assert products[0]["price"] == pytest.approx(129.99)
    assert products[1]["brand"] == "UrbanThread"

    bare = '[{"id": "X-1", "title": "Thing", "price": 10}]'
    assert len(parse_feed_text(bare, fmt="json")) == 1


def test_bad_price_strings_become_none():
    csv = (
        "id,title,price,sale_price,currency\n"
        "A-1,Freebie,free,,USD\n"
        "A-2,Comma Price,\"1,299.00\",,USD\n"
        "A-3,Dollar Price,$19.99,,USD\n"
        "A-4,Empty Price,,,USD\n"
    )
    products = parse_feed_text(csv, fmt="csv")
    assert products[0]["price"] is None
    assert products[1]["price"] == pytest.approx(1299.00)
    assert products[2]["price"] == pytest.approx(19.99)
    assert products[3]["price"] is None


def test_missing_fields_get_sane_defaults():
    products = parse_feed_text("id,title\nB-1,Only A Title\n", fmt="csv")
    assert len(products) == 1
    product = products[0]
    assert product["id"] == "B-1"
    assert product["title"] == "Only A Title"
    assert product["price"] is None
    assert product["sale_price"] is None
    assert product["currency"] == "USD"
    assert product["availability"] == "in stock"
    assert product["condition"] == "new"
    assert product["stock"] is None
    assert product["brand"] is None


def test_field_aliases():
    # "name" -> title, "product_type" -> category, "image" -> image_link.
    csv = (
        "id,name,product_type,image,price\n"
        "C-1,Aliased Thing,Tools > Hand,https://example.com/i.jpg,12.50\n"
    )
    (product,) = parse_feed_text(csv, fmt="csv")
    assert product["title"] == "Aliased Thing"
    assert product["category"] == "Tools > Hand"
    assert product["image_link"] == "https://example.com/i.jpg"


def test_parse_feed_from_file(tmp_path):
    path = tmp_path / "feed.csv"
    path.write_text(SAMPLE_CSV, encoding="utf-8")
    products = parse_feed(str(path))
    assert len(products) == 2
    assert products[0]["id"] == "SKU-1"

    xml_path = tmp_path / "feed.xml"
    xml_path.write_text(SAMPLE_XML, encoding="utf-8")
    assert len(parse_feed(str(xml_path))) == 2

    json_path = tmp_path / "feed.json"
    json_path.write_text(SAMPLE_JSON, encoding="utf-8")
    assert len(parse_feed(str(json_path))) == 2


def test_parse_feed_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        parse_feed("/nonexistent/no-such-feed.csv")


@pytest.mark.skipif(
    not os.path.exists(EXAMPLES_CSV), reason="examples feed not present"
)
def test_examples_csv_feed():
    products = parse_feed(EXAMPLES_CSV)
    assert len(products) == 12
    ids = {p["id"] for p in products}
    assert "ELEC-001" in ids and "TOOL-002" in ids
    headphones = next(p for p in products if p["id"] == "ELEC-001")
    assert headphones["price"] == pytest.approx(129.99)
    assert headphones["sale_price"] == pytest.approx(89.99)
    assert headphones["category"] == "Electronics > Audio"
    # Every product has all canonical fields present (None allowed).
    for field in ("id", "title", "description", "price", "sale_price",
                  "currency", "link", "image_link", "brand", "category",
                  "availability", "stock", "condition", "gtin", "delivery_info"):
        assert field in headphones


@pytest.mark.skipif(
    not os.path.exists(EXAMPLES_XML), reason="examples XML feed not present"
)
def test_examples_xml_feed_matches_csv_ids():
    xml_products = parse_feed(EXAMPLES_XML)
    csv_products = parse_feed(EXAMPLES_CSV)
    assert {p["id"] for p in xml_products} <= {p["id"] for p in csv_products}
    assert len(xml_products) >= 2
