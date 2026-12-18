"""Google Ads module tests (deterministic parts only).

Covers original features:
- G1 search ads generation from feed (campaigns + RSA copy)
- G2 keyword generation (semantic core from title/brand/category)
- G3 error detection (duplicates and mistakes)
- G6 real-time updates (ads reflect feed changes — a changed title or
      price produces different keywords / ad copy)
"""

from feedforge.google_ads import (
    DESCRIPTION_MAX,
    HEADLINE_MAX,
    detect_errors,
    fix_suggestion,
    generate_campaign,
    generate_keywords,
    generate_rsa,
)

from helpers import make_product


# ---------------------------------------------------------------- keywords G2

def test_keywords_from_title_brand_category():
    keywords = generate_keywords(make_product())
    assert "headphones" in keywords
    assert "soundwave" in keywords
    assert "audio" in keywords  # leaf of "Electronics > Audio"
    assert "electronics" in keywords
    assert keywords == [k.lower() for k in keywords]  # all lowercase
    assert len(keywords) == len(set(keywords))  # deduplicated
    assert len(keywords) <= 12  # default cap


def test_keywords_include_brand_title_phrase():
    keywords = generate_keywords(make_product())
    assert "soundwave wireless noise-cancelling headphones" in keywords


def test_keywords_empty_product():
    assert generate_keywords({}) == []
    assert generate_keywords(make_product(title="", brand="", category="",
                                          description="")) == []


def test_keywords_respect_max():
    keywords = generate_keywords(make_product(), max_keywords=3)
    assert len(keywords) == 3


# --------------------------------------------------------------------- RSA G1

def test_rsa_respects_length_limits():
    long_title = make_product(
        title="Wireless Noise-Cancelling Headphones With Extra Long Title "
              "That Keeps Going And Going")
    rsa = generate_rsa(long_title)
    assert rsa["headlines"], "at least one headline"
    assert len(rsa["headlines"]) <= 15
    assert all(len(h) <= HEADLINE_MAX for h in rsa["headlines"])
    assert all(len(d) <= DESCRIPTION_MAX for d in rsa["descriptions"])
    assert len(rsa["descriptions"]) <= 4
    assert rsa["final_url"] == long_title["link"]


def test_rsa_sale_product_mentions_saving():
    rsa = generate_rsa(make_product())
    assert any("Save" in h or "Sale" in h for h in rsa["headlines"])
    # Non-sale product gets no "Save" headline.
    plain = generate_rsa(make_product(sale_price=None))
    assert not any(h.startswith("Save") for h in plain["headlines"])


def test_rsa_empty_product_still_valid():
    rsa = generate_rsa({})
    assert all(len(h) <= HEADLINE_MAX for h in rsa["headlines"])
    assert all(len(d) <= DESCRIPTION_MAX for d in rsa["descriptions"])
    assert rsa["final_url"] == ""


# -------------------------------------------------------------- campaign G1

def test_generate_campaign_one_per_product():
    products = [make_product(), make_product(id="SKU-2", title="Denim Jacket")]
    campaign = generate_campaign(products)
    assert len(campaign["campaigns"]) == 2
    first = campaign["campaigns"][0]
    assert first["product_id"] == "SKU-1"
    assert first["keywords"]
    assert first["rsa"]["headlines"]
    assert campaign["campaigns"][1]["product_id"] == "SKU-2"


def test_generate_campaign_empty_feed():
    assert generate_campaign([]) == {"campaigns": []}


# ------------------------------------------------------------- error detection G3

CLEAN = make_product()


def test_detect_errors_clean_product():
    assert detect_errors([CLEAN]) == []


def test_detect_errors_duplicate_title_and_id():
    products = [make_product(),
                make_product(id="SKU-1"),  # same id, same title
                make_product(id="SKU-9")]  # same title, new id
    errors = detect_errors(products)
    types = [e["type"] for e in errors]
    assert "duplicate_id" in types
    assert "duplicate_title" in types


def test_detect_errors_missing_fields():
    bad = make_product(id="BAD", title="", price=None, link="", image_link="")
    errors = detect_errors([bad])
    types = {e["type"] for e in errors}
    assert {"missing_title", "missing_price", "missing_link",
            "missing_image_link"} <= types
    assert all("BAD" in str(e["product_id"]) for e in errors)


def test_detect_errors_invalid_price_and_short_title():
    errors = detect_errors([make_product(price=0)])
    assert any(e["type"] == "invalid_price" for e in errors)
    errors = detect_errors([make_product(title="AB")])
    assert any(e["type"] == "title_too_short" for e in errors)


def test_detect_errors_overlong_ad_copy():
    ads = [{"product_id": "SKU-1",
            "rsa": {"headlines": ["x" * 31],
                    "descriptions": ["y" * 91],
                    "final_url": ""}}]
    errors = detect_errors([CLEAN], ads=ads)
    types = {e["type"] for e in errors}
    assert {"headline_too_long", "description_too_long",
            "missing_final_url"} <= types


def test_fix_suggestion_is_helpful():
    for error_type in ("duplicate_title", "missing_price", "missing_link",
                       "headline_too_long", "description_too_long",
                       "missing_final_url", "duplicate_id"):
        suggestion = fix_suggestion({"type": error_type})
        assert isinstance(suggestion, str) and len(suggestion) > 5
    # Unknown error types still get a generic suggestion, never a crash.
    assert fix_suggestion({"type": "mystery"}) != ""
    assert fix_suggestion({}) != ""


# ------------------------------------------------------- real-time updates G6

def test_ads_reflect_feed_changes():
    before = generate_campaign([make_product()])
    after = generate_campaign([make_product(title="Wired Earbuds Pro",
                                            price=49.99, sale_price=None)])
    assert before["campaigns"][0]["rsa"] != after["campaigns"][0]["rsa"]
    assert before["campaigns"][0]["keywords"] != after["campaigns"][0]["keywords"]
