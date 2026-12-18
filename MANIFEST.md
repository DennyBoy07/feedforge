# FeedForge — file manifest

Free clean-room clone of G-MOS Creatives (G-MOS by Promodo Inc.). Version 1.0.0.
Self-score: 9/10 (see COMPARISON.md). Tests: 128 passed, 0 failed.

Counts exclude `__pycache__`, `*.pyc`, `demo-output/`, `.git` and `.pytest_cache`.

## Per-folder counts

| Folder | Files |
|---|---|
| Project root (`~/workspace/feedforge/`) | 8 |
| `.github/workflows/` | 1 |
| `feedforge/` (package) | 22 |
| `tests/` | 11 |
| `examples/` | 4 |
| **Grand total** | **46** |

## Project root (8)

- BLUEPRINT.md
- COMPARISON.md
- LICENSE (MIT)
- README.md
- RESEARCH_ORIGINAL.md
- MANIFEST.md (this file)
- pyproject.toml
- requirements.txt

## .github/workflows/ (1)

- ci.yml

## feedforge/ package (22)

- __init__.py
- __main__.py
- ads_editor.py
- brandkit.py
- byok.py
- channels.py
- cli.py
- demo.py
- diff.py
- discount.py
- export.py
- feed.py
- formatting.py
- google_ads.py
- groups.py
- labels.py
- mapping.py
- preview.py
- renderer.py
- rules.py
- templates.py
- variants.py

## tests/ (11)

- conftest.py
- helpers.py
- test_demo_cli.py
- test_export_channels.py
- test_feed.py
- test_formatting_discount.py
- test_google_ads.py
- test_groups_variants_diff.py
- test_labels_editor_byok.py
- test_renderer.py
- test_templates_rules.py

## examples/ (4)

- sample_brand_kit.json
- sample_design.json
- sample_feed.csv (12 products)
- sample_feed.xml (6 products)

## Grand total: 46 files
