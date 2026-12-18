"""Labels, ads editor and BYOK slot tests.

Covers original features:
- G4 integrated editor (fix ads mistakenly rejected by Google)
- G5 bid & budget management — BYOK Google Ads API slot (stub by design)
- G7 intelligent product labelling / Zombie SKU detection
"""

import pytest

from feedforge.ads_editor import AdsStore
from feedforge.byok import GoogleAdsApiSlot
from feedforge.labels import detect_zombie_skus, label_products

from helpers import make_product

CONFIG = {"api_key": "test-key-123", "customer_id": "123-456-7890",
          "developer_token": "test-dev-token"}


def _labels_by_id(entries):
    return {entry["product_id"]: entry["labels"] for entry in entries}


# ------------------------------------------------------------------ labels G7

def test_label_bestseller_low_stock_out_of_stock():
    products = [
        make_product(id="HIGH", stock=42),                    # bestseller
        make_product(id="LOW", stock=3, sale_price=None),     # low-stock
        make_product(id="OUT", stock=0, sale_price=None),     # out-of-stock
        make_product(id="SALE", stock=10),                    # on-sale
    ]
    labels = _labels_by_id(label_products(products))
    assert "bestseller" in labels["HIGH"]
    assert "low-stock" in labels["LOW"]
    assert "out-of-stock" in labels["OUT"]
    assert "on-sale" in labels["SALE"]
    assert "on-sale" not in labels["LOW"]
    assert "zombie" not in labels["HIGH"]


def test_label_out_of_stock_by_availability():
    products = [make_product(id="OOS", availability="out_of_stock", stock=5)]
    labels = _labels_by_id(label_products(products))
    assert "out-of-stock" in labels["OOS"]


def test_zombie_sku_no_performance_no_stock():
    # No performance data + zero stock = zombie.
    zombie = make_product(id="Z1", stock=0, sale_price=None)
    healthy = make_product(id="OK", stock=42)
    assert detect_zombie_skus([zombie, healthy]) == ["Z1"]
    labels = _labels_by_id(label_products([zombie, healthy]))
    assert "zombie" in labels["Z1"]
    assert "zombie" not in labels["OK"]


def test_zombie_sku_no_performance_no_price():
    no_price = make_product(id="Z2", price=None, sale_price=None, stock=10)
    assert detect_zombie_skus([no_price]) == ["Z2"]


def test_zombie_sku_high_impressions_no_clicks():
    products = [make_product(id="Z3"), make_product(id="OK2")]
    performance = {
        "Z3": {"clicks": 0, "impressions": 250, "conversions": 0},
        "OK2": {"clicks": 12, "impressions": 400, "conversions": 2},
    }
    assert detect_zombie_skus(products, performance) == ["Z3"]
    labels = _labels_by_id(label_products(products, performance))
    assert "zombie" in labels["Z3"]
    assert "bestseller" in labels["OK2"]  # strong performance


def test_zombie_sku_low_impressions_not_zombie():
    products = [make_product(id="P")]
    performance = {"P": {"clicks": 0, "impressions": 50, "conversions": 0}}
    assert detect_zombie_skus(products, performance) == []


def test_label_products_returns_every_product():
    products = [make_product(id="A"), make_product(id="B")]
    labelled = label_products(products)
    assert len(labelled) == 2
    assert {entry["product_id"] for entry in labelled} == {"A", "B"}
    assert all(isinstance(entry["labels"], list) for entry in labelled)


# -------------------------------------------------------------- ads editor G4

def _sample_ad(ad_id="ad-1"):
    return {
        "id": ad_id,
        "product_id": "SKU-1",
        "headlines": ["Wireless Headphones", "Shop Now"],
        "descriptions": ["Great sound, great price."],
        "final_url": "https://example.com/products/headphones",
        "link": "https://example.com/products/headphones",
    }


def test_ads_store_crud(tmp_path):
    path = tmp_path / "ads.json"
    store = AdsStore(str(path))
    assert store.load() == []  # missing file -> empty store

    store.add(_sample_ad())
    assert store.get("ad-1")["headlines"][0] == "Wireless Headphones"
    store.edit("ad-1", headlines=["New Headline"])
    assert store.get("ad-1")["headlines"] == ["New Headline"]
    store.save()

    reloaded = AdsStore(str(path))
    reloaded.load()
    assert reloaded.get("ad-1")["headlines"] == ["New Headline"]
    assert reloaded.delete("ad-1") is True
    assert reloaded.get("ad-1") is None
    assert reloaded.delete("ad-1") is False  # already gone


def test_ads_store_add_requires_id():
    store = AdsStore(":memory:")
    with pytest.raises(ValueError):
        store.add({"headlines": ["No id here"]})


def test_ads_store_edit_unknown_raises():
    store = AdsStore(":memory:")
    with pytest.raises(KeyError):
        store.edit("missing", headlines=["x"])


def test_ads_store_fix_truncates_and_fills_url(tmp_path):
    store = AdsStore(str(tmp_path / "ads.json"))
    store.add({
        "id": "bad-1",
        "product_id": "SKU-1",
        "headlines": ["This headline is definitely way too long for Google"],
        "descriptions": ["x" * 120],
        "final_url": "",
        "link": "https://example.com/products/headphones",
    })
    fixed = store.fix("bad-1")
    assert all(len(h) <= 30 for h in fixed["headlines"])
    assert all(len(d) <= 90 for d in fixed["descriptions"])
    assert fixed["final_url"] == "https://example.com/products/headphones"


def test_ads_store_fix_unknown_raises():
    store = AdsStore(":memory:")
    with pytest.raises(KeyError):
        store.fix("missing")


def test_ads_store_save_and_load_round_trip(tmp_path):
    path = tmp_path / "ads.json"
    store = AdsStore(str(path))
    store.add(_sample_ad("a"))
    store.add(_sample_ad("b"))
    store.save()
    other = AdsStore(str(path))
    assert len(other.load()) == 2


# -------------------------------------------------------------------- BYOK G5

def test_byok_unconfigured_raises(monkeypatch):
    for var in ("GOOGLE_ADS_API_KEY", "GOOGLE_ADS_CUSTOMER_ID",
                "GOOGLE_ADS_DEVELOPER_TOKEN"):
        monkeypatch.delenv(var, raising=False)
    slot = GoogleAdsApiSlot({})
    assert slot.is_configured() is False
    status = slot.status()
    assert status["configured"] is False
    assert status["mode"] == "stub"
    with pytest.raises(RuntimeError):
        slot.push_ads([{"headlines": ["x"]}])
    with pytest.raises(RuntimeError):
        slot.set_budget("campaign-1", 100)


def test_byok_partial_config_is_not_configured():
    slot = GoogleAdsApiSlot({"api_key": "only-one-key"})
    assert slot.is_configured() is False
    with pytest.raises(RuntimeError):
        slot.push_ads([])


def test_byok_configured_slot_is_dry_run_only():
    slot = GoogleAdsApiSlot(CONFIG)
    assert slot.is_configured() is True
    result = slot.push_ads([{"id": "ad-1"}, {"id": "ad-2"}])
    assert result["status"] == "dry-run"
    assert result["count"] == 2
    budget = slot.set_budget("campaign-1", 500)
    assert budget["status"] == "dry-run"
    assert budget["campaign_id"] == "campaign-1"
    # The slot never exposes credential values in its status output.
    assert CONFIG["api_key"] not in str(slot.status())
    assert CONFIG["developer_token"] not in str(slot.status())
