"""FeedForge — free clean-room clone of a feed-to-creative renderer.

Parses product feeds (CSV / XML / JSON), applies brand kits, templates,
rules and discounts, and renders ad creatives with Pillow. No network
calls at runtime except optional feed/image fetches.
"""

__version__ = "1.0.0"

from .feed import parse_feed, parse_feed_text, fetch_url, SUPPORTED_FORMATS
from .formatting import format_price, capitalise, format_field
from .brandkit import BrandKit, DEFAULT_KIT
from .templates import list_templates, get_template, load_design, save_design, validate_design
from .rules import evaluate_condition, should_show, SALE_ACTIVE
from .discount import discount_pct, discount_amount, is_on_sale
from .groups import assign_group, group_products
from .mapping import apply_mapping, map_field
from .renderer import render_creative, render_all_sizes, SIZES
from .variants import make_variants, seasonal_variant
from .diff import fingerprint, diff_feeds, plan_regeneration
from .export import build_enriched_feed, write_enriched_feed
from .channels import CHANNEL_PRESETS, FUNNEL_PRESETS, preset_for, sizes_for

__all__ = [
    "__version__",
    "parse_feed", "parse_feed_text", "fetch_url", "SUPPORTED_FORMATS",
    "format_price", "capitalise", "format_field",
    "BrandKit", "DEFAULT_KIT",
    "list_templates", "get_template", "load_design", "save_design", "validate_design",
    "evaluate_condition", "should_show", "SALE_ACTIVE",
    "discount_pct", "discount_amount", "is_on_sale",
    "assign_group", "group_products",
    "apply_mapping", "map_field",
    "render_creative", "render_all_sizes", "SIZES",
    "make_variants", "seasonal_variant",
    "fingerprint", "diff_feeds", "plan_regeneration",
    "build_enriched_feed", "write_enriched_feed",
    "CHANNEL_PRESETS", "FUNNEL_PRESETS", "preset_for", "sizes_for",
]
