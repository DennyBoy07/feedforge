"""Intelligent product labelling, including Zombie SKU detection.

Labels describe what Google (and the feed owner) should do with a
product. They are computed deterministically from the feed fields plus
optional performance data::

    performance = {
        "sku-1": {"clicks": 12, "impressions": 400, "conversions": 2},
    }

Zombie SKU definition (deterministic, as documented here and in the
research notes): a product is a zombie when it has **no performance
data at all** and (its stock is 0 **or** its price is missing), **or**
when it does have performance data with **0 clicks despite high
impressions** (>= 100 impressions). Such products are the ones Google
deprioritises — they eat crawl/ad budget without returning anything.
"""

from __future__ import annotations

__all__ = ["label_products", "detect_zombie_skus"]

HIGH_STOCK = 20
LOW_STOCK = 5
ZOMBIE_IMPRESSIONS = 100


def _as_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _is_out_of_stock(product):
    availability = str(product.get("availability") or "").lower()
    if availability == "out_of_stock":
        return True
    stock = _as_float(product.get("stock"))
    return stock is not None and stock == 0


def _is_zombie(product, performance):
    """Apply the Zombie SKU definition to one product."""
    pid = product.get("id")
    perf = (performance or {}).get(pid) if pid is not None else None

    if perf is None:
        # No performance data at all: zombie only if it cannot sell
        # (no stock) or cannot be priced (no price).
        price = product.get("price")
        return _is_out_of_stock(product) or price in (None, "")

    clicks = perf.get("clicks") or 0
    impressions = perf.get("impressions") or 0
    return clicks == 0 and impressions >= ZOMBIE_IMPRESSIONS


def detect_zombie_skus(products, performance=None):
    """Return the ids of the zombie SKUs in *products*."""
    return [
        product.get("id")
        for product in products
        if _is_zombie(product, performance)
    ]


def label_products(products, performance=None):
    """Label every product.

    Returns a list of ``{"product_id": ..., "labels": [...]}`` dicts.
    Labels:

    * ``"bestseller"`` — high stock (>= 20) or strong performance
      (>= 10 clicks, or >= 1 conversion with >= 100 impressions),
    * ``"low-stock"`` — 1..5 units in stock,
    * ``"out-of-stock"`` — availability ``out_of_stock`` or stock == 0,
    * ``"on-sale"`` — a sale_price lower than the regular price,
    * ``"new"`` — explicitly flagged new (``is_new`` truthy or
      availability ``preorder``),
    * ``"zombie"`` — see :func:`detect_zombie_skus`.
    """
    performance = performance or {}
    labelled = []

    for product in products:
        pid = product.get("id")
        labels = []

        stock = _as_float(product.get("stock"))
        perf = performance.get(pid) or {}
        clicks = perf.get("clicks") or 0
        impressions = perf.get("impressions") or 0
        conversions = perf.get("conversions") or 0

        if _is_out_of_stock(product):
            labels.append("out-of-stock")
        elif stock is not None and stock <= LOW_STOCK:
            labels.append("low-stock")

        if _is_zombie(product, performance):
            labels.append("zombie")

        sale = _as_float(product.get("sale_price"))
        price = _as_float(product.get("price"))
        if sale is not None and price is not None and sale < price:
            labels.append("on-sale")

        if product.get("is_new") or str(product.get("availability") or "").lower() == "preorder":
            labels.append("new")

        if (
            (stock is not None and stock >= HIGH_STOCK)
            or clicks >= 10
            or (conversions >= 1 and impressions >= 100)
        ):
            labels.append("bestseller")

        labelled.append({"product_id": pid, "labels": labels})

    return labelled
