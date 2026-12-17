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

## Lighthouse: four original reports

Empty storefront navigation was audited on loopback HTTP with Lighthouse 13.9.0 and Chromium 158, in fresh browser profiles with the standard mobile (412×823) and desktop (1350×940) presets.

| Preset | Performance, before → after | Accessibility, before → after | Full HTML reports |
| --- | ---: | ---: | --- |
| Mobile | 100 → 100 | 91 → 100 | [Before](docs/evidence/lighthouse/before-mobile.html) · [After](docs/evidence/lighthouse/after-mobile.html) |
| Desktop | 89 → 100 | 91 → 100 | [Before](docs/evidence/lighthouse/before-desktop.html) · [After](docs/evidence/lighthouse/after-desktop.html) |

Desktop CLS was 0.224 → 0.039 in the saved run. Transfer size was unchanged at 32,606 bytes in all four reports. The rerun reproduced the desktop scores; mobile baseline performance changed from 100 to 77 because of a load-time layout shift, while the improved mobile remained at 100. These are lab snapshots, not field Core Web Vitals. The unchanged SEO score (92/100) reflects a failed local robots.txt fetch under the storefront's strict CSP, not an indexing check. Lighthouse audits the initial storefront; Playwright and axe separately cover the checkout.

[Summary JSON](docs/evidence/lighthouse/summary.json) · [Rerun summary](docs/evidence/lighthouse/repeat-summary.json) · [All original reports and raw LHRs](docs/evidence/lighthouse/) · [Lighthouse documentation](https://github.com/GoogleChrome/lighthouse/blob/main/docs/readme.md).

Run the audit with Node.js 24+ and an installed Chrome or Chromium:

```bash
npm --prefix tools/lighthouse ci --ignore-scripts
npm --prefix tools/lighthouse run audit
```

Set `CHROME_PATH` to override browser discovery or `SITEUX_LH_OUTPUT` to write the files elsewhere. The GitHub Actions workflow uploads fresh `siteux-lighthouse-reports` artifacts.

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
