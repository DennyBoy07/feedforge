"""Bring-your-own-key slot for Google's closed bid/budget system.

Google Ads bidding and budget control live inside Google's closed
system. FeedForge does **not** re-implement it and never makes a real
network call. This module is a stub that holds the user's own Google
Ads credentials (API key, customer id, developer token) so that a
future real integration has a defined place to plug in — exactly the
way a BYOK slot works elsewhere in FeedForge.

Configuration comes from the constructor or the environment::

    GOOGLE_ADS_API_KEY, GOOGLE_ADS_CUSTOMER_ID, GOOGLE_ADS_DEVELOPER_TOKEN

Nothing here is sent anywhere.
"""

from __future__ import annotations

import os

__all__ = ["GoogleAdsApiSlot"]

_MISSING_NOTE = (
    "Google Ads API not configured — set GOOGLE_ADS_API_KEY, "
    "GOOGLE_ADS_CUSTOMER_ID and GOOGLE_ADS_DEVELOPER_TOKEN "
    "(or pass them to GoogleAdsApiSlot)."
)


class GoogleAdsApiSlot:
    """Stub for the Google Ads API (bid & budget management)."""

    def __init__(self, config=None):
        config = dict(config or {})
        self.api_key = config.get("api_key") or os.environ.get("GOOGLE_ADS_API_KEY")
        self.customer_id = config.get("customer_id") or os.environ.get(
            "GOOGLE_ADS_CUSTOMER_ID"
        )
        self.developer_token = config.get("developer_token") or os.environ.get(
            "GOOGLE_ADS_DEVELOPER_TOKEN"
        )

    def is_configured(self):
        """True only when all three credentials are present."""
        return bool(self.api_key and self.customer_id and self.developer_token)

    def status(self):
        """Describe the slot without ever exposing credential values."""
        return {
            "configured": self.is_configured(),
            "mode": "stub",
            "note": (
                "BYOK slot: real push requires your own Google Ads account "
                "and credentials."
                if self.is_configured()
                else _MISSING_NOTE
            ),
        }

    def push_ads(self, ads):
        """Dry-run push of *ads*.

        Raises ``RuntimeError`` unless configured; when configured it
        still performs no network call and returns a dry-run report.
        """
        if not self.is_configured():
            raise RuntimeError(_MISSING_NOTE)
        return {
            "status": "dry-run",
            "count": len(ads),
            "note": (
                "BYOK slot: real push requires your own Google Ads account "
                "+ credentials"
            ),
        }

    def set_budget(self, campaign_id, budget):
        """Dry-run budget change for *campaign_id* (same guard as push)."""
        if not self.is_configured():
            raise RuntimeError(_MISSING_NOTE)
        return {
            "status": "dry-run",
            "campaign_id": campaign_id,
            "budget": budget,
            "note": (
                "BYOK slot: real push requires your own Google Ads account "
                "+ credentials"
            ),
        }
