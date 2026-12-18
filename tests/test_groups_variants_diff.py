"""Groups, variants and feed-diff tests.

Covers original features:
- C7  product groups (different designs by promotion/category/criteria)
- C9  auto-regeneration on feed change (diff -> plan)
- C12 variations for seasonal campaigns, promotions and A/B tests
"""

import pytest

from feedforge.diff import diff_feeds, fingerprint, plan_regeneration
from feedforge.groups import assign_group, group_products
from feedforge.templates import get_template
from feedforge.variants import make_variants, seasonal_variant

from helpers import make_product

GROUPS = [
    {"name": "electronics-sale", "design": "electronics",
     "criteria": {"and": [
         {"field": "category", "op": "contains", "value": "Electronics"},
         {"field": "sale_price", "op": "exists"},
     ]}},
    {"name": "electronics", "design": "electronics",
     "criteria": {"field": "category", "op": "contains", "value": "Electronics"}},
    {"name": "fashion", "design": "fashion",
     "criteria": {"field": "category", "op": "contains", "value": "Fashion"}},
    {"name": "everything-else", "design": "generic", "criteria": None},
]


# ------------------------------------------------------------------ groups C7

def test_assign_group_first_match_wins():
    assert assign_group(make_product(), GROUPS) == "electronics-sale"
    assert assign_group(make_product(sale_price=None), GROUPS) == "electronics"
    jacket = make_product(category="Fashion > Jackets", sale_price=None)
    assert assign_group(jacket, GROUPS) == "fashion"
    other = make_product(category="Garden", sale_price=None)
    assert assign_group(other, GROUPS) == "everything-else"


def test_assign_group_no_match_returns_none():
    fashion_only = [GROUPS[2]]  # only matches Fashion products
    assert assign_group(make_product(), fashion_only) is None
    assert assign_group(make_product(), []) is None
    assert assign_group(make_product(), None) is None


def test_assign_group_by_price_criteria():
    groups = [
        {"name": "premium", "design": "generic",
         "criteria": {"field": "price", "op": "gte", "value": 100}},
        {"name": "budget", "design": "generic",
         "criteria": {"field": "price", "op": "lt", "value": 100}},
    ]
    assert assign_group(make_product(price=129.99), groups) == "premium"
    assert assign_group(make_product(price=9.99), groups) == "budget"


def test_group_products_buckets():
    products = [
        make_product(id="A", sale_price=89.99),
        make_product(id="B", sale_price=None),
        make_product(id="C", category="Fashion > Shoes", sale_price=None),
    ]
    buckets = group_products(products, GROUPS)
    assert [p["id"] for p in buckets["electronics-sale"]] == ["A"]
    assert [p["id"] for p in buckets["electronics"]] == ["B"]
    assert [p["id"] for p in buckets["fashion"]] == ["C"]


def test_group_products_ungrouped_under_none():
    buckets = group_products([make_product()], [GROUPS[2]])  # fashion only
    assert buckets[None][0]["id"] == "SKU-1"


# --------------------------------------------------------------- variants C12

def test_make_variants_ab_test():
    design = get_template("generic")
    defs = [
        {"name": "control", "accent": "#2563EB"},
        {"name": "variant-b", "accent": "#DC2626", "badge_text": "SALE"},
    ]
    results = make_variants(make_product(), design, None, defs)
    assert len(results) == 2
    names = [name for name, _ in results]
    assert names == ["control", "variant-b"]
    for _, image in results:
        assert image.size == (1080, 1080)
    # Different accents render different images.
    assert results[0][1].tobytes() != results[1][1].tobytes()


def test_make_variants_empty_defs():
    assert make_variants(make_product(), get_template("generic"), None, []) == []


def test_seasonal_variant_christmas():
    name, image = seasonal_variant(make_product(), get_template("generic"),
                                   None, "christmas")
    assert name == "christmas"
    assert image.size == (1080, 1080)
    plain = seasonal_variant(make_product(), get_template("generic"),
                             None, "black-friday")
    assert plain[0] == "black-friday"
    assert plain[1].tobytes() != image.tobytes()


def test_seasonal_variant_unknown_season_raises():
    with pytest.raises(ValueError):
        seasonal_variant(make_product(), get_template("generic"), None, "easter")


# -------------------------------------------------------------------- diff C9

def test_fingerprint_is_stable_and_price_sensitive():
    product = make_product()
    assert fingerprint(product) == fingerprint(dict(product))
    changed = make_product(price=99.99)
    assert fingerprint(changed) != fingerprint(product)
    # Changing a non-visual field (description is not fingerprinted) does
    # not change the fingerprint.
    assert fingerprint(make_product(description="different words")) == fingerprint(product)


def test_diff_feeds_changed_price():
    old = [make_product(id="A"), make_product(id="B")]
    new = [make_product(id="A", price=99.99),  # changed
           make_product(id="B"),               # unchanged
           make_product(id="C")]               # added
    diff = diff_feeds(old, new)
    assert [p["id"] for p in diff["changed"]] == ["A"]
    assert [p["id"] for p in diff["unchanged"]] == ["B"]
    assert [p["id"] for p in diff["added"]] == ["C"]
    assert diff["removed"] == []


def test_diff_feeds_removed_and_unchanged():
    old = [make_product(id="A"), make_product(id="B")]
    new = [make_product(id="A")]
    diff = diff_feeds(old, new)
    assert [p["id"] for p in diff["removed"]] == ["B"]
    assert [p["id"] for p in diff["unchanged"]] == ["A"]
    assert diff["added"] == [] and diff["changed"] == []


def test_plan_regeneration_only_changed_and_added():
    diff = diff_feeds(
        [make_product(id="A"), make_product(id="B")],
        [make_product(id="A", sale_price=10.0), make_product(id="B"),
         make_product(id="C")],
    )
    plan = plan_regeneration(diff)
    assert set(plan) == {"A", "C"}
    assert "B" not in plan
    # Identical feeds need no regeneration at all.
    assert plan_regeneration(diff_feeds([make_product()], [make_product()])) == []
