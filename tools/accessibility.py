"""Run axe checks against the local demo. Supply a local, pinned axe.min.js via SITEUX_AXE_PATH."""
import json
from pathlib import Path
import os

from playwright.sync_api import sync_playwright
from tools.harness import EVIDENCE, launch, open_store, serve

tags = ["wcag2a","wcag2aa","wcag21a","wcag21aa"]
axe = Path(os.environ["SITEUX_AXE_PATH"])
results = {}
with serve() as url, sync_playwright() as playwright:
    browser = launch(playwright)
    for variant in ["before", "after", "studio"]:
        ctx = browser.new_context(viewport={"width":390,"height":844}, reduced_motion="reduce")
        ctx.add_init_script(path=axe)
        page = ctx.new_page()
        if variant == "studio":
            page.goto(url + "/")
            page.get_by_role("button", name="После", exact=True).click()
        else:
            open_store(page, url, variant)
            page.locator("button[data-add=nord]").click()
            page.locator("#next").click()
        result = page.evaluate("(tags)=>axe.run({runOnly:{type:'tag',values:tags}})", tags)
        results[variant] = {
            "axe": result["testEngine"]["version"],
            "violations": [{ "id": entry["id"], "impact": entry["impact"], "nodes": [node["target"] for node in entry["nodes"]] } for entry in result["violations"]],
            "incomplete_ids": [entry["id"] for entry in result["incomplete"]],
        }
        ctx.close()
    browser.close()
print(json.dumps(results, ensure_ascii=False))
if any(results[variant]["violations"] for variant in ["after", "studio"]):
    raise SystemExit("Unexpected axe violations in the improved store or live wrapper.")
if not results["before"]["violations"]:
    raise SystemExit("Baseline deliberately has failing rules; none found.")
(EVIDENCE/"axe-results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
