"""Templates, brand kit, rules and field-mapping tests.

Covers original features:
- C4  ready-made template library
- C5  flexible conditions / rules
- C15 brand kit management
- C16 feed-field mapping
- C2  custom designs (template/design dict shape + validation)
"""

import copy

import pytest

from feedforge.brandkit import DEFAULT_KIT, BrandKit
from feedforge.mapping import apply_mapping, map_field
from feedforge.rules import evaluate_condition, should_show
from feedforge.templates import get_template, list_templates, validate_design

from helpers import EXAMPLES_DESIGN, EXAMPLES_KIT, make_product


# ------------------------------------------------------------- brand kit C15

def test_default_kit_exists():
    assert DEFAULT_KIT.name == "Default"
    assert DEFAULT_KIT.primary_color.startswith("#")
    assert DEFAULT_KIT.accent_color.startswith("#")
    assert "heading" in DEFAULT_KIT.fonts and "body" in DEFAULT_KIT.fonts


def test_brandkit_round_trip_dict():
    kit = BrandKit(name="Acme", primary_color="#111111", accent_color="#FF0000")
    restored = BrandKit.from_dict(kit.to_dict())
    assert restored == kit
    assert restored.name == "Acme"
    assert restored.accent_color == "#FF0000"


def test_brandkit_from_dict_ignores_unknown_keys():
    kit = BrandKit.from_dict({"name": "X", "not_a_field": 123})
    assert kit.name == "X"


def test_brandkit_save_load(tmp_path):
    kit = BrandKit(name="Shop", primary_color="#123456", logo_path=None)
    path = tmp_path / "kit.json"
    assert kit.save(str(path)) == str(path)
    loaded = BrandKit.load(str(path))
    assert loaded == kit


# -------------------------------------------------------------- templates C4

def test_list_templates_has_at_least_six():
    names = list_templates()
    assert len(names) >= 6
    for expected in ("electronics", "fashion", "food", "beauty", "tools", "generic"):
        assert expected in names


def test_every_template_is_valid():
    for name in list_templates():
        design = get_template(name)
        assert validate_design(design) == []
        assert design["name"] == name
        assert design["size"] == [1080, 1080]
        assert design["elements"], "template must have elements"
        types = {el["type"] for el in design["elements"]}
        assert "title" in types and "price" in types and "product_image" in types


def test_get_template_returns_a_copy():
    first = get_template("generic")
    first["elements"].append({"type": "title"})
    second = get_template("generic")
    assert len(second["elements"]) != len(first["elements"])


def test_get_template_unknown_raises():
    with pytest.raises(KeyError):
        get_template("no-such-template")


def test_validate_design():
    good = get_template("fashion")
    assert validate_design(good) == []

    assert validate_design({"name": "x"})  # missing keys reported
    bad_size = copy.deepcopy(good)
    bad_size["size"] = [0, -5]
    assert validate_design(bad_size)
    bad_type = copy.deepcopy(good)
    bad_type["elements"] = [{"type": "explosion", "x": 0, "y": 0, "w": 1, "h": 1}]
    assert validate_design(bad_type)
    assert validate_design("not a dict")
    assert validate_design({**good, "elements": "nope"})


# ----------------------------------------------------------------- rules C5

PRODUCT = make_product()  # price 129.99, sale 89.99, stock 42, brand SoundWave


@pytest.mark.parametrize(
    "cond,expected",
    [
        ({"field": "brand", "op": "eq", "value": "SoundWave"}, True),
        ({"field": "brand", "op": "eq", "value": "Other"}, False),
        ({"field": "brand", "op": "ne", "value": "Other"}, True),
        ({"field": "title", "op": "contains", "value": "headphones"}, True),
        ({"field": "title", "op": "contains", "value": "TOASTER"}, False),
        ({"field": "price", "op": "gt", "value": 100}, True),
        ({"field": "price", "op": "lt", "value": 100}, False),
        ({"field": "price", "op": "gte", "value": 129.99}, True),
        ({"field": "price", "op": "lte", "value": 129.99}, True),
        ({"field": "sale_price", "op": "exists"}, True),
        ({"field": "gtin", "op": "exists"}, True),
        ({"field": "missing_field", "op": "exists"}, False),
        ({"field": "missing_field", "op": "is_empty"}, True),
        ({"field": "title", "op": "is_empty"}, False),
    ],
)
def test_evaluate_condition_ops(cond, expected):
    assert evaluate_condition(PRODUCT, cond) is expected


def test_evaluate_condition_and_or():
    both = {"and": [
        {"field": "brand", "op": "eq", "value": "SoundWave"},
        {"field": "price", "op": "gt", "value": 100},
    ]}
    assert evaluate_condition(PRODUCT, both) is True
    one_fails = {"and": [
        {"field": "brand", "op": "eq", "value": "SoundWave"},
        {"field": "price", "op": "gt", "value": 999},
    ]}
    assert evaluate_condition(PRODUCT, one_fails) is False
    either = {"or": [
        {"field": "brand", "op": "eq", "value": "Nope"},
        {"field": "stock", "op": "gte", "value": 40},
    ]}
    assert evaluate_condition(PRODUCT, either) is True
    neither = {"or": [
        {"field": "brand", "op": "eq", "value": "Nope"},
        {"field": "stock", "op": "gte", "value": 1000},
    ]}
    assert evaluate_condition(PRODUCT, neither) is False
    # Nested and/or.
    nested = {"and": [
        {"or": [
            {"field": "brand", "op": "eq", "value": "Nope"},
            {"field": "brand", "op": "eq", "value": "SoundWave"},
        ]},
        {"field": "sale_price", "op": "exists"},
    ]}
    assert evaluate_condition(PRODUCT, nested) is True


def test_evaluate_condition_date_range():
    in_range = {"date_range": {"start": "2026-12-01", "end": "2026-12-31"}}
    assert evaluate_condition(PRODUCT, in_range, now="2026-12-15") is True
    assert evaluate_condition(PRODUCT, in_range, now="2027-01-05") is False
    assert evaluate_condition(PRODUCT, in_range, now="2026-11-30") is False
    # Open-ended range: only a start bound.
    open_ended = {"date_range": {"start": "2026-12-01"}}
    assert evaluate_condition(PRODUCT, open_ended, now="2027-06-01") is True


def test_sale_active_sentinel():
    product = make_product(sale_start="2026-12-01", sale_end="2026-12-31")
    assert evaluate_condition(product, {"field": "sale_active", "op": "eq"},
                               now="2026-12-15") is True
    assert evaluate_condition(product, {"field": "sale_active", "op": "eq"},
                               now="2027-01-10") is False


def test_should_show():
    assert should_show({"type": "title"}, PRODUCT) is True  # no condition
    badge = {"type": "badge",
             "condition": {"field": "sale_price", "op": "exists"}}
    assert should_show(badge, PRODUCT) is True
    assert should_show(badge, make_product(sale_price=None)) is False
    hidden = {"type": "badge",
              "condition": {"field": "price", "op": "gt", "value": 999}}
    assert should_show(hidden, PRODUCT) is False
    assert should_show(None, PRODUCT) is False
    assert should_show({}, PRODUCT) is False


# -------------------------------------------------------------- mapping C16

def test_map_field():
    assert map_field(PRODUCT, "title") == PRODUCT["title"]
    assert map_field(PRODUCT, "nope") is None
    assert map_field(None, "title") is None


def test_apply_mapping_by_type_and_index():
    design = get_template("generic")
    mapped = apply_mapping(design, {"title": "title", "price": "price"}, PRODUCT)
    title_el = next(el for el in mapped["elements"] if el["type"] == "title")
    price_el = next(el for el in mapped["elements"] if el["type"] == "price")
    assert title_el["value"] == PRODUCT["title"]
    assert price_el["value"] == PRODUCT["price"]
    # The original design is untouched (deep copy).
    assert "value" not in next(
        el for el in design["elements"] if el["type"] == "title")

    by_index = apply_mapping(design, {0: "brand"}, PRODUCT)
    assert by_index["elements"][0]["value"] == "SoundWave"


def test_apply_mapping_unknown_field_is_none():
    design = get_template("generic")
    mapped = apply_mapping(design, {"brand": "missing_field"}, PRODUCT)
    brand_el = next(el for el in mapped["elements"] if el["type"] == "brand")
    assert brand_el["value"] is None


def test_examples_design_and_kit_load(tmp_path):
    import json

    import os

    if not (os.path.exists(EXAMPLES_DESIGN) and os.path.exists(EXAMPLES_KIT)):
        pytest.skip("examples design/kit not present")
    with open(EXAMPLES_DESIGN, encoding="utf-8") as handle:
        design = json.load(handle)
    assert validate_design(design) == []
    kit = BrandKit.load(EXAMPLES_KIT)
    assert kit.name == "Sample Store"
