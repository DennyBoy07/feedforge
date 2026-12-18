"""Integrated editor for Google Ads (RSA) data.

Ads are plain dicts with an ``"id"`` field, stored as a JSON list in one
file. The store is deliberately simple: load, edit, save. Auto-fixes in
:meth:`AdsStore.fix` apply the deterministic corrections an editor
would offer for ads Google rejected — truncating over-long headlines
and descriptions and filling a missing final URL from the product link.
"""

from __future__ import annotations

import json
import os

__all__ = ["AdsStore"]

HEADLINE_MAX = 30
DESCRIPTION_MAX = 90


def _truncate(text, limit):
    text = str(text).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].strip()
    return cut or text[:limit]


class AdsStore:
    """JSON-backed store of ad dicts, keyed by their ``"id"`` field."""

    def __init__(self, path):
        self.path = str(path)
        self._ads = []

    def load(self):
        """Load ads from the JSON file; missing file means an empty store."""
        if not os.path.exists(self.path):
            self._ads = []
            return self._ads
        with open(self.path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict):
            data = data.get("ads") or data.get("campaigns") or []
        if not isinstance(data, list):
            raise ValueError(f"Ads file {self.path!r} does not contain a JSON list.")
        self._ads = list(data)
        return self._ads

    def save(self, ads=None):
        """Write ads (default: the loaded list) back to the JSON file."""
        if ads is not None:
            self._ads = list(ads)
        directory = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(directory, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(self._ads, handle, indent=2, ensure_ascii=False)
        return self.path

    def add(self, ad):
        """Append *ad* (a dict with an ``"id"`` field) and return it."""
        if not isinstance(ad, dict) or "id" not in ad:
            raise ValueError("Ad must be a dict with an 'id' field.")
        self._ads.append(dict(ad))
        return self._ads[-1]

    def get(self, ad_id):
        """Return the ad with *ad_id*, or ``None`` if not found."""
        for ad in self._ads:
            if ad.get("id") == ad_id:
                return ad
        return None

    def edit(self, ad_id, **fields):
        """Update the fields of the ad with *ad_id*; returns the updated ad.

        Raises ``KeyError`` when no ad with that id exists.
        """
        ad = self.get(ad_id)
        if ad is None:
            raise KeyError(f"No ad with id {ad_id!r}.")
        ad.update(fields)
        return ad

    def delete(self, ad_id):
        """Remove the ad with *ad_id*; returns True if one was removed."""
        for index, ad in enumerate(self._ads):
            if ad.get("id") == ad_id:
                del self._ads[index]
                return True
        return False

    def fix(self, ad_id, errors=None):
        """Apply automatic fixes to the ad with *ad_id* and return it.

        Fixes applied (regardless of *errors*, which only documents why
        the fix was requested):

        * headlines longer than 30 chars are truncated,
        * descriptions longer than 90 chars are truncated,
        * a missing ``final_url`` is filled from the ad's ``link`` or
          ``product_link`` field when one is present.

        Raises ``KeyError`` when no ad with that id exists.
        """
        ad = self.get(ad_id)
        if ad is None:
            raise KeyError(f"No ad with id {ad_id!r}.")

        # Headlines/descriptions may live at top level or inside an "rsa" dict.
        rsa = ad.get("rsa")
        target = rsa if isinstance(rsa, dict) else ad

        headlines = target.get("headlines")
        if isinstance(headlines, list):
            target["headlines"] = [
                _truncate(headline, HEADLINE_MAX) for headline in headlines
            ]
        descriptions = target.get("descriptions")
        if isinstance(descriptions, list):
            target["descriptions"] = [
                _truncate(description, DESCRIPTION_MAX) for description in descriptions
            ]

        if not (target.get("final_url") or "").strip():
            fallback = ad.get("link") or ad.get("product_link") or ""
            if fallback:
                target["final_url"] = fallback

        return ad
