# SiteUX Lab — ecommerce website usability audit

**The business question:** where does the shopping flow get in the customer's way? The mobile layout hides navigation, shipping cost appears late, and checkout fields do not explain what needs fixing.

**The deliverable:** two working versions of a synthetic coffee storefront, an interactive comparison workbench, and a client-ready Russian PDF backed by real browser captures. Both versions support a cart and a complete practice checkout. The improved version has responsive navigation, explicit CTAs, earlier shipping totals, and actionable form errors.

[Client PDF (Russian)](docs/evidence/client-report.pdf) · [Desktop screenshot](docs/evidence/studio-desktop.png) · [Portfolio card](PORTFOLIO.md) · [Русский](README.md)

## Run the demo

```bash
python3 tools/serve.py
```

Open **http://127.0.0.1:8080**, choose a version or side-by-side mode, and try the phone layout. Pick “Северный сад”, add one pack, then find the courier price. Use `DEMO` and pick a time slot to complete the flow. Nothing is transmitted or charged. Carts are isolated for each version, stored only in tab session storage, and cleared by the workbench's reset control.

## Observed results

| Check | Before | After |
| --- | ---: | ---: |
| Horizontal overflow at 390 CSS pixels | 476 px | 0 px |
| Fully visible header navigation links | 0 of 3 | 3 of 3 |
| Checkout fields with persistent labels | 0 of 2 | 2 of 2 |
| Clicks to discover courier cost | 4 | 3 |
| Automated axe rule violations on the inspected surface | 2 rules | 0 rules |

Measured in Chromium 158, at 390×844 over local HTTP, 11 fresh browser contexts per version. Both versions transferred the same number of bytes; site speed has **not** been shown to improve. See the [full measurements](docs/evidence/measurements.json) and [axe results, including incomplete checks](docs/evidence/axe-results.json). The case is a demonstration, not field research, a paying-client deployment, or evidence of conversion uplift. Automated checks do not certify WCAG conformance.

## Architecture and checks

The static `docs/` directory works on ordinary HTTP hosting or GitHub Pages. Assets are first-party and no analytics/SDK is loaded. Content Security Policy blocks form submissions and prevents storefront network requests. There is no backend, real order or payment integration.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
python -m unittest -v
python -m tools.measure
# Optional: point to an existing, pinned local axe-core@4.10.3 asset.
SITEUX_AXE_PATH=/path/to/axe.min.js python -m tools.accessibility
python -m tools.report
```

The browser tests cover navigation, viewport boundaries, checkout, delivery recalculation, validation/focus, session isolation, resetting the comparison and the downloadable PDF. GitHub Actions runs browser acceptance and the automated accessibility audit. PDF generation uses installed DejaVu fonts, with a `DEJAVU_DIR` override. Captured evidence is included; physical iOS devices and live payments were not tested.
