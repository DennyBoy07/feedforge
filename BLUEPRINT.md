# FeedForge — blueprint

Free clean-room clone of G-MOS Creatives (Promodo). Stack: Python 3.11+
standard library + Pillow. No paid keys, no network calls at runtime
except optional feed/image fetches (both fail soft to offline fallbacks).

## Architecture

```
feed (CSV/XML/JSON, file or URL)
  └─> normalised product dicts (Google Shopping fields)
        ├─> google_ads ──> keywords / RSA ads / campaign / error detection
        ├─> labels ──> product labels + zombie SKUs
        ├─> ads_editor ──> JSON store of ads, editable + auto-fix
        ├─> byok ──> Google Ads API slot (dry-run stub, no network)
        └─> creative pipeline ──> enriched XML feed / gallery / CLI demo
              groups ──> which design per product
              mapping ──> feed fields into design elements
              rules ──> which elements show
              discount + formatting ──> what the overlays say
              templates + brandkit ──> what the creative looks like
              renderer ──> Pillow canvas (placeholder if image unreachable)
              variants ──> seasonal / promo / A-B renders
              diff ──> what changed since last feed (re-render only that)
              export ──> enriched feed XML per channel preset
              channels ──> channel + funnel presets (sizes/formats)
              preview ──> standalone HTML gallery
              demo ──> offline end-to-end run on examples/sample_feed.csv
              cli ──> `feedforge` subcommands (see README)
```

Everything is deterministic and offline. Modules import each other only
downwards: `renderer` depends on `rules`, `discount`, `formatting`,
`brandkit`; `variants` depends on `renderer`; `demo`/`cli` depend on
everything above them. `google_ads`, `labels`, `ads_editor`, `byok` are
independent of the rendering pipeline.

## Module map

| Module | Responsibility | Tests |
|---|---|---|
| `feed` | Parse CSV / XML (RSS 2.0, `g:` namespace) / JSON feeds, file or URL; normalise to canonical product dicts; loose price parsing (`$19.99`, `1,299.00`, `129.99 USD`) | `test_feed.py` |
| `formatting` | `format_price(value, currency)`, `capitalise(text, mode)` (title/upper/lower/sentence/first), `format_field` | `test_formatting_discount.py` |
| `brandkit` | `BrandKit` dataclass (colours, fonts, logo path), `to_dict`/`from_dict`/`save`/`load`, `DEFAULT_KIT` | `test_templates_rules.py` |
| `templates` | 6 built-in designs (`list_templates`, `get_template`, `load_design`, `save_design`, `validate_design`) | `test_templates_rules.py` |
| `rules` | `evaluate_condition` (eq/ne/contains/gt/lt/gte/lte/exists/is_empty, `and`/`or`, `date_range`, `sale_active` sentinel), `should_show` | `test_templates_rules.py` |
| `discount` | `discount_pct`, `discount_amount`, `is_on_sale` from price/sale_price | `test_formatting_discount.py` |
| `groups` | `assign_group` (first matching criteria wins; `criteria: None` = catch-all), `group_products` (ungrouped under `None`) | `test_groups_variants_diff.py` |
| `mapping` | `apply_mapping(design, mapping, product)` — by element index or element type; fills each element's `value`; `map_field` | `test_templates_rules.py` |
| `renderer` | `render_creative(product, design, brand_kit, size, output_path)` → PIL Image; `render_all_sizes`; `SIZES` (square 1080×1080, landscape 1200×628, story 1080×1920, feed 1200×1200, portrait 1080×1350). Unreachable product image → placeholder tile. Design coordinates are in 1080×1080 design space and scaled to the output size. | `test_renderer.py` |
| `variants` | `make_variants(product, design, brand_kit, variant_defs)` → list of `(name, Image)`; `seasonal_variant(..., season)` for `christmas`, `black-friday`, `summer-sale` | `test_groups_variants_diff.py` |
| `diff` | `fingerprint` (SHA-256 of id/title/price/sale_price/availability/image_link), `diff_feeds` → `{added, removed, changed, unchanged}`, `plan_regeneration` → ids of added + changed | `test_groups_variants_diff.py` |
| `export` | `build_enriched_feed(products, image_map, channel)` → XML string; `write_enriched_feed(...)` → path | `test_export_channels.py` |
| `channels` | `CHANNEL_PRESETS` (9 channels, each with `sizes` + `format`), `FUNNEL_PRESETS` (5 funnels, each with `channels` + `sizes`), `preset_for`, `sizes_for` | `test_export_channels.py` |
| `google_ads` | `generate_keywords` (≤12, lowercase, deduped), `generate_rsa` (≤15 headlines ≤30 chars, ≤4 descriptions ≤90 chars), `generate_campaign`, `detect_errors`, `fix_suggestion` | `test_google_ads.py` |
| `ads_editor` | `AdsStore(path)` — JSON-backed `load`/`save`/`add`/`get`/`edit`/`delete`/`fix` (truncates over-long copy, fills missing `final_url`) | `test_labels_editor_byok.py` |
| `labels` | `label_products` (bestseller / low-stock / out-of-stock / on-sale / new / zombie), `detect_zombie_skus` | `test_labels_editor_byok.py` |
| `byok` | `GoogleAdsApiSlot(config)` — `is_configured`, `status` (never exposes credential values), `push_ads` / `set_budget` (raise `RuntimeError` unless configured; dry-run only when configured) | `test_labels_editor_byok.py` |
| `preview` | `build_gallery(images, output_path, title)` → standalone HTML page; images copied next to the HTML file | `test_demo_cli.py` |
| `demo` | `run_demo(output_dir)` → `{products: int, images: [paths], feed_xml: path, gallery: path}`; renders the first 4 sample products at square + landscape | `test_demo_cli.py` |
| `cli` | `main(argv)` — subcommands render/demo/export/ads/keywords/labels/preview/templates/version; missing files exit 2 with a one-line error | `test_demo_cli.py` |

## Data model

A product is a plain dict with Google Shopping field names:

```python
{
    "id": "ELEC-001", "title": "...", "description": "...",
    "price": 129.99, "sale_price": 89.99, "currency": "USD",
    "link": "https://...", "image_link": "https://...",
    "brand": "SoundWave", "category": "Electronics > Audio",
    "availability": "in stock", "stock": 42, "condition": "new",
    "gtin": "850012345678", "delivery_info": "Free delivery in 2 days",
    "sale_start": "2026-12-01", "sale_end": "2026-12-31",
    "custom_label_0": ...,  # ... custom_label_4, "mpn"
}
```

Missing fields normalise to `None` (with `currency="USD"`,
`availability="in stock"`, `condition="new"` as defaults). Prices are
`float` or `None`; loose strings (`$19.99`, `1,299.00`) are parsed,
unparseable ones (`free`) become `None`.

## Design JSON schema

```json
{
  "name": "generic", "category": "generic",
  "size": [1080, 1080],
  "background": "#FFFFFF", "accent": "#2563EB", "text_color": "#111827",
  "elements": [
    {"type": "product_image", "field": "image_link",
     "x": 90, "y": 90, "w": 900, "h": 560, "font_size": 0, "color": "#FFFFFF"},
    {"type": "title", "field": "title",
     "x": 90, "y": 690, "w": 900, "h": 110, "font_size": 44, "color": "#111827"},
    {"type": "price", "field": "price",
     "x": 90, "y": 830, "w": 420, "h": 80, "font_size": 56, "color": "#2563EB"},
    {"type": "badge", "field": "sale_price",
     "x": 760, "y": 60, "w": 260, "h": 90, "font_size": 44, "color": "#DC2626",
     "condition": {"field": "sale_price", "op": "exists"}},
    {"type": "brand", "field": "brand",
     "x": 90, "y": 950, "w": 500, "h": 50, "font_size": 30, "color": "#6B7280"},
    {"type": "delivery", "field": "delivery_info",
     "x": 600, "y": 950, "w": 390, "h": 50, "font_size": 26, "color": "#6B7280"}
  ]
}
```

- Element `type` is one of `product_image`, `title`, `price`, `badge`,
  `brand`, `delivery` (enforced by `validate_design`).
- Coordinates are in design space (`size`, default 1080×1080) and are
  scaled to the render size.
- `condition` is a rules-engine condition dict (see below); an element
  with no condition always shows.
- The `badge` element draws `-{pct}%` when the product is on sale,
  otherwise `SALE`; the `price` element draws the sale price with the
  struck-through old price when on sale.
- A design's own `background`/`accent`/`text_color` win over the brand
  kit's; the kit fills in whatever the design leaves out.

### Condition shape

```json
{"field": "price", "op": "gt", "value": 100}
{"field": "sale_price", "op": "exists"}
{"and": [{...}, {...}]}
{"or": [{...}, {...}]}
{"date_range": {"start": "2026-12-01", "end": "2026-12-31"}}
{"field": "sale_active", "op": "eq"}
```

Ops: `eq`, `ne`, `contains`, `gt`, `lt`, `gte`, `lte`, `exists`,
`is_empty`. `sale_active` is true when `now` falls inside the product's
`sale_start`/`sale_end` window (or the product has a `sale_price` when
no window is set).

## Render pipeline

```
parse_feed → product dicts
  → assign_group (which design per product)
  → apply_mapping (feed fields into design elements)
  → render_creative per product × size:
       canvas in design background (or brand-kit background)
       for each element, if should_show(element, product):
           product_image → download or placeholder tile
           title → wrapped text (≤3 lines)
           price → sale price + struck-through old price, or plain price
           badge → -{pct}% / SALE pill
           brand → upper-cased brand name
           delivery → delivery_info text
       brand footer if the design has no brand element
       logo overlay if the kit points at a readable image file
  → render_all_sizes / make_variants / seasonal_variant
  → export.build_enriched_feed (XML) + preview.build_gallery (HTML)
```

Re-rendering on feed change: `diff_feeds(old, new)` fingerprints each
product; `plan_regeneration(diff)` returns only the added + changed ids,
so only those creatives need redrawing.

## Google Ads pipeline

```
parse_feed → product dicts
  → generate_keywords (title words, brand, category path, description words)
  → generate_rsa (headlines ≤30 chars, descriptions ≤90 chars)
  → generate_campaign → {"campaigns": [{product_id, keywords, rsa}]}
  → detect_errors (duplicates, missing title/price/link/image, invalid
       price, out-of-stock on sale, over-long copy, missing final_url)
  → fix_suggestion(error) → one-line fix
  → AdsStore: load / edit / fix / save the ad JSON
  → labels: label_products / detect_zombie_skus
  → byok.GoogleAdsApiSlot: dry-run push only (see README)
```

Zombie SKU definition (deterministic): no performance data at all and
(stock is 0 or price is missing), **or** performance data with 0 clicks
despite ≥100 impressions.

## Channel / funnel presets

Channel presets (9): `meta` (1080×1080, 1200×628, 1080×1920),
`tiktok` (1080×1920, 1080×1080), `pinterest` (1000×1500, 1080×1080),
`snapchat` (1080×1920), `reddit` (1200×628, 1080×1080), `chatgpt`
(1080×1080, 1200×628), `bing` (1200×628, 1080×1080), `klaviyo`
(1200×1200, 1080×1080), `email` (1200×628, 600×600). Each preset also
carries a `format` (`png` or `jpg`) and an aspect label.

Funnel presets (5): `ppc` (bing, chatgpt), `paid_social` (meta, tiktok,
pinterest, snapchat, reddit), `retargeting` (meta, tiktok, reddit),
`email` (email, klaviyo), `retention` (email, klaviyo, meta) — each with
its own size list. Every funnel channel is a valid channel preset.
