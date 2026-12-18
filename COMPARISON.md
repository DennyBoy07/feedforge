# FeedForge vs G-MOS Creatives — 24-feature comparison

Scope: the 24 features counted **before** building, from
[RESEARCH_ORIGINAL.md](RESEARCH_ORIGINAL.md) (G-MOS by Promodo; Creatives
module from $79/mo, Google Ads module from $69/mo, no free plan).
Status is what the tests in `tests/` actually verify against the code in
`feedforge/` — run `python3 -m pytest tests/ -q` to reproduce.
Test run at writing time: **128 passed, 0 failed** (verified by the
coordinator after fixing the two CLI bugs noted below).

## Creatives module (C1–C17)

| # | Feature | Status | Evidence |
|---|---|---|---|
| C1 | Connect a product feed (CSV / XML / JSON, file or URL) | done | `feed.py` — `parse_feed`, `parse_feed_text`; `tests/test_feed.py` (CSV, RSS `g:` XML, JSON, bad prices, missing fields, examples feed) |
| C2 | Custom designs — brand fonts, colours, logos + dynamic data from any feed field | done | `templates.py`, `brandkit.py`, `renderer.py`; `tests/test_templates_rules.py`, `tests/test_renderer.py` |
| C3 | Data formatting — capitalisation, price / currency display | done | `formatting.py`; `tests/test_formatting_discount.py` (all 5 modes, USD/EUR/GBP/INR/JPY) |
| C4 | Ready-made template library | done | `templates.py` — 6 templates (electronics, fashion, food, beauty, tools, generic); `tests/test_templates_rules.py` |
| C5 | Flexible conditions / rules | done | `rules.py`; `tests/test_templates_rules.py` (all 10 ops, and/or, date ranges, `sale_active`, `should_show`) |
| C6 | Automatic discount calculation | done | `discount.py`; `tests/test_formatting_discount.py` (pct/amount, edge cases) |
| C7 | Product groups by promotion / category / criteria | done | `groups.py`; `tests/test_groups_variants_diff.py` |
| C8 | Large catalogs — one design across thousands of products | done | `renderer.render_all_sizes`, `demo.py`; `tests/test_renderer.py`, `tests/test_demo_cli.py` (12-product sample feed rendered end-to-end; 1M-SKU speed itself is untested — see README) |
| C9 | Auto-regeneration on feed change | done | `diff.py`; `tests/test_groups_variants_diff.py` (changed price → changed, unchanged → unchanged, plan = added + changed only) |
| C10 | XML image feed output (enriched feed) | done | `export.py`; `tests/test_export_channels.py` (XML parses, contains rendered image links) |
| C11 | Multi-channel publish | done | `channels.py` — all 9 presets (meta, tiktok, pinterest, snapchat, reddit, chatgpt, bing, klaviyo, email); `tests/test_export_channels.py` |
| C12 | Variations for seasonal campaigns, promotions, A/B tests | done | `variants.py`; `tests/test_groups_variants_diff.py` (A/B + christmas/black-friday seasonal) |
| C13 | Funnel-wide use | done | `channels.py` — all 5 presets (ppc, paid_social, retargeting, email, retention); `tests/test_export_channels.py` |
| C14 | One design reused across channels (multiple sizes) | done | `renderer.SIZES` (5 sizes); `tests/test_renderer.py` (`render_all_sizes` verifies every size) |
| C15 | Brand kit management | done | `brandkit.py`; `tests/test_templates_rules.py` (round-trip, save/load, `DEFAULT_KIT`) |
| C16 | Feed-field mapping | done | `mapping.py`; `tests/test_templates_rules.py` (by index and by type) |
| C17 | Price / promo / badge overlays | done | `renderer.py`; `tests/test_renderer.py` (sale vs non-sale renders differ; badge hidden without a sale price) |

## Google Ads module — deterministic parts (G1–G7)

| # | Feature | Status | Evidence |
|---|---|---|---|
| G1 | Search ads generation from feed (campaigns + RSA copy) | done | `google_ads.py`; `tests/test_google_ads.py` (headline ≤30, description ≤90, campaign per product) |
| G2 | Keyword generation (semantic core) | done | `google_ads.generate_keywords`; `tests/test_google_ads.py` (title/brand/category words, deduped, capped) |
| G3 | Error detection (duplicates, mistakes) | done | `google_ads.detect_errors`; `tests/test_google_ads.py` (duplicate id/title, missing fields, invalid price, over-long copy) |
| G4 | Integrated editor — fix rejected ads | done | `ads_editor.py` (`AdsStore`); `tests/test_labels_editor_byok.py` (CRUD, fix truncates + fills URL) |
| G5 | Bid & budget management | **partial** | `byok.py` — `GoogleAdsApiSlot` is a bring-your-own-key slot **by design**: unconfigured it raises `RuntimeError`; configured it returns a dry-run report and makes **no network call**. Real bid/budget push needs the user's own Google Ads account and a live integration plugged into this slot. `tests/test_labels_editor_byok.py` verifies the stub contract. |
| G6 | Real-time updates (ads reflect feed changes) | done | `google_ads.generate_campaign` + `diff.py`; `tests/test_google_ads.py` (changed title/price → different keywords and RSA copy) |
| G7 | Intelligent product labelling / Zombie SKU detection | done | `labels.py`; `tests/test_labels_editor_byok.py` (bestseller/low-stock/out-of-stock/on-sale/zombie, both zombie branches) |

## Score: 9/10

23 of the 24 features are fully done and verified by tests; the single
deduction is G5, which is a BYOK stub by design rather than a live
integration. Google's bidding and budget control live inside Google's
closed system, so no free clone can implement a real push without the
user's own Google Ads account and credentials — the slot holds exactly
that place (credentials in, dry-run report out, no network call, no
credential values ever exposed in `status()`), and the tests verify the
whole contract. Everything else — feed parsing, rendering, templates,
rules, groups, variants, diff, export, all 9 channel and 5 funnel
presets, keywords, RSA ads, error detection, the editor and the labels —
is implemented and covered by the offline test-suite.

## Known defects found by the tests — both fixed by the coordinator

1. `feedforge demo` via the CLI crashed: `cli.py` called
`len(products)` but `demo.run_demo()` returns `products` as an **int**
count, so `main(["demo", ...])` raised `TypeError`. Fixed: use the int
directly. Re-verified: `python3 -m feedforge demo` exits 0 and the
full suite is now **128 passed, 0 failed**.
2. `cmd_render` built the brand kit with `BrandKit(kit_data)` (dict
passed positionally, so the kit was silently ignored). Fixed:
`BrandKit.from_dict(kit_data)`. Re-verified with
`--brand-kit examples/sample_brand_kit.json` rendering 12 creatives.
