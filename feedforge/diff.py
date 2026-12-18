"""Feed diffing: fingerprint products and plan re-renders on feed change."""

import hashlib
import json

_FINGERPRINT_FIELDS = ("id", "title", "price", "sale_price", "availability",
                       "image_link")


def fingerprint(product):
    """SHA-256 of the product's stable fields (the ones that affect a creative)."""
    stable = {field: product.get(field) for field in _FINGERPRINT_FIELDS}
    payload = json.dumps(stable, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def diff_feeds(old_products, new_products):
    """Compare two product lists by id.

    Returns {"added": [...], "removed": [...], "changed": [...],
    "unchanged": [...]} — each a list of product dicts (removed: old ones).
    """
    old_by_id = {p.get("id"): p for p in old_products or []}
    new_by_id = {p.get("id"): p for p in new_products or []}
    added, removed, changed, unchanged = [], [], [], []
    for pid, product in new_by_id.items():
        if pid not in old_by_id:
            added.append(product)
        elif fingerprint(product) != fingerprint(old_by_id[pid]):
            changed.append(product)
        else:
            unchanged.append(product)
    for pid, product in old_by_id.items():
        if pid not in new_by_id:
            removed.append(product)
    return {"added": added, "removed": removed,
            "changed": changed, "unchanged": unchanged}


def plan_regeneration(diff):
    """Return the ids that need re-rendering: added + changed products."""
    ids = []
    for key in ("added", "changed"):
        for product in diff.get(key, []):
            ids.append(product.get("id"))
    return ids
