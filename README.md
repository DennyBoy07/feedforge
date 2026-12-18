# FeedForge

**FeedForge is a free, clean-room, MIT-licensed clone of G-MOS Creatives.**
Turn a product feed into on-brand ad creatives and Google Ads — locally,
offline, with no paid plan and no API keys.

G-MOS (by Promodo) is a paid product: the Creatives module starts at
$79/month and the Google Ads module at $69/month, with no free plan
(2-week trial only). FeedForge re-implements the same 24 features from
public documentation of the product — no original code, assets, designs
or branding are used. See
[RESEARCH_ORIGINAL.md](RESEARCH_ORIGINAL.md) for the sources and
[COMPARISON.md](COMPARISON.md) for the feature-by-feature parity check.

## Install

Python 3.11+ and Pillow are the only requirements.

```bash
git clone https://github.com/DennyBoy07/feedforge.git
cd feedforge
pip install -e .          # or: pip install -r requirements.txt
```

## Quickstart

```bash
# 1. Render creatives for every product in a feed
feedforge render --feed examples/sample_feed.csv --design generic --out out/

# 2. Run the offline demo (renders 8 creatives + enriched feed + gallery)
feedforge demo --out demo-output

# 3. Export an enriched XML feed with the finished image links
feedforge export --feed examples/sample_feed.csv --images out/ \
    --out enriched.xml --channel meta

# 4. Build a preview gallery of your creatives
feedforge preview --images out/ --out gallery.html

# 5. See the available templates / version
feedforge templates
feedforge version
```

Or use it as a library:

```python
from feedforge import parse_feed, get_template, render_creative
from feedforge import generate_campaign, detect_errors

products = parse_feed("examples/sample_feed.csv")
image = render_creative(products[0], get_template("electronics"),
                        size=(1080, 1080), output_path="creative.png")
campaign = generate_campaign(products)   # keywords + RSA ads per product
errors = detect_errors(products)         # duplicates, missing fields, ...
```

## CLI reference

| Command | What it does |
|---|---|
| `feedforge render --feed F --design D --out DIR [--size S] [--channel C] [--brand-kit K]` | Render one creative per product. `--design` is a template name (`electronics`, `fashion`, `food`, `beauty`, `tools`, `generic`) or a design JSON path. `--size` is `square` (1080×1080), `landscape` (1200×628), `story` (1080×1920), `feed` (1200×1200) or `portrait` (1080×1350). |
| `feedforge demo [--out DIR]` | Offline demo: sample feed → creatives → enriched feed → gallery. |
| `feedforge export --feed F --images DIR\|MAP --out FILE [--channel C]` | Write an enriched XML feed (RSS 2.0, `g:` namespace) with rendered image links. `--images` is a directory of images or a JSON `{product_id: image}` map. |
| `feedforge ads --feed F --out FILE` | Generate keywords + RSA ads per product and detect feed errors; writes a JSON report. |
| `feedforge keywords --feed F` | Print generated keywords per product. |
| `feedforge labels --feed F [--performance FILE]` | Print product labels (bestseller, low-stock, out-of-stock, on-sale, zombie). |
| `feedforge preview --images DIR --out FILE` | Build a standalone HTML gallery of creative images. |
| `feedforge templates` | List the built-in templates. |
| `feedforge version` | Print the version. |

Missing input files exit with code 2 and a one-line error, never a traceback.

## Features (mapped to the original's 24)

**Creatives module (C1–C17)**

| # | Feature | FeedForge |
|---|---|---|
| C1 | Connect a product feed (CSV / XML / JSON, file or URL) | `feedforge.feed` — `parse_feed`, `parse_feed_text` |
| C2 | Custom designs — brand fonts, colours, logos + dynamic data from any feed field | `templates` + `brandkit` + `renderer` |
| C3 | Data formatting — capitalisation, price / currency display | `feedforge.formatting` |
| C4 | Ready-made template library | 6 templates: electronics, fashion, food, beauty, tools, generic |
| C5 | Flexible conditions / rules (element shows only when data/dates match) | `feedforge.rules` |
| C6 | Automatic discount calculation from price fields | `feedforge.discount` |
| C7 | Product groups — different designs by promotion / category / criteria | `feedforge.groups` |
| C8 | Large catalogs — one design across thousands of products | `renderer.render_all_sizes`, `demo` (12-product sample feed) |
| C9 | Auto-regeneration on feed change — only affected images redrawn | `feedforge.diff` |
| C10 | XML image feed output (enriched feed with finished images) | `feedforge.export` |
| C11 | Multi-channel publish | 9 presets: Meta, TikTok, Pinterest, Snapchat, Reddit, ChatGPT, Bing Ads, Klaviyo, email |
| C12 | Variations for seasonal campaigns, promotions, A/B tests | `feedforge.variants` |
| C13 | Funnel-wide use | 5 presets: PPC, paid social, retargeting, email, retention |
| C14 | One design reused across channels (multiple sizes/formats) | `renderer.SIZES` (5 sizes) |
| C15 | Brand kit management | `feedforge.brandkit` (`BrandKit`, `DEFAULT_KIT`, JSON save/load) |
| C16 | Feed-field mapping | `feedforge.mapping` |
| C17 | Price / promo / badge overlays | renderer draws price, sale price, `-%` badge, delivery info |

**Google Ads module — deterministic parts (G1–G7)**

| # | Feature | FeedForge |
|---|---|---|
| G1 | Search ads generation from feed (campaigns + RSA copy) | `feedforge.google_ads` |
| G2 | Keyword generation (semantic core from title/brand/category) | `generate_keywords` |
| G3 | Error detection (duplicates, missing fields, overlong copy) | `detect_errors` + `fix_suggestion` |
| G4 | Integrated editor — fix rejected ads | `feedforge.ads_editor` (`AdsStore`) |
| G5 | Bid & budget management | BYOK slot — see below |
| G6 | Real-time updates (ads reflect feed changes) | `generate_campaign` re-runs from the current feed; `diff` finds what changed |
| G7 | Intelligent product labelling / Zombie SKU detection | `feedforge.labels` |

## Google Ads API — BYOK note (G5)

Google's bidding and budget control live inside Google's closed system,
so FeedForge does **not** re-implement them. `feedforge.byok.GoogleAdsApiSlot`
is a bring-your-own-key slot: pass your own credentials
(`api_key`, `customer_id`, `developer_token`, or the environment variables
`GOOGLE_ADS_API_KEY`, `GOOGLE_ADS_CUSTOMER_ID`,
`GOOGLE_ADS_DEVELOPER_TOKEN`) and it reports as configured. Until then
`push_ads()` / `set_budget()` raise `RuntimeError`, and even when
configured they perform a **dry run only — no network call is ever made**.
A real live push needs your own Google Ads account and a future integration
plugged into this slot.

## Not yet tested — you can test it yourself

- **Live Meta / Google ad-platform push** needs your own ad accounts and
  keys; the export produces the enriched feed and the BYOK slot is a
  dry-run stub, so no live push has been exercised.
- **Render speed at 1M SKUs** is untested on this machine; the renderer is
  local and per-product, so large catalogs are a machine/time limit, not
  a code limit. The bundled demo uses 12 products.
- **Real product-photo download quality** depends on the image URLs in
  your feed; when a photo cannot be downloaded (offline, 404, bad URL)
  a clean placeholder tile is drawn instead — that fallback is tested.

## Shortcomings

Physical / external limits only — no code or capability gaps against the
24-feature scope:

- No hosted service: FeedForge runs locally; there is no cloud dashboard,
  no scheduled sync, and no hosted image CDN (image URLs in the enriched
  feed are local paths or URLs you supply).
- Live platform push (Meta / Google Ads APIs) is a BYOK dry-run slot, not
  a live integration (see above).
- The template library is 6 clean-room designs, not G-MOS's exact
  templates (those are the vendor's own designs and are not copied).
- Million-SKU throughput and real-photo quality are untested (see above).

## Tests

```bash
python3 -m pytest tests/ -q
```

127 tests, offline only (tmp dirs, inline sample products, the bundled
`examples/` feed; unreachable image URLs point at `127.0.0.1:1` so the
placeholder path is exercised without any network).

## License

MIT — see [LICENSE](LICENSE).
