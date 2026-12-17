"""Capture browser evidence. Local fixture only, no analytics/traffic is sent."""
import argparse
from datetime import datetime, timezone
import json
from statistics import median

from playwright.sync_api import expect, sync_playwright
from tools.harness import EVIDENCE, launch, open_store, serve

WIDTH, HEIGHT = 390, 844
SAMPLES = 11
ENGINE_METRICS = """() => {
 const nav = performance.getEntriesByType('navigation')[0];
 const resources = performance.getEntriesByType('resource');
 const visibleNav = [...document.querySelectorAll('header nav a')].filter(a => {
   const r = a.getBoundingClientRect(); return r.width > 0 && r.left >= 0 && r.right <= innerWidth + 0.1;
 }).length;
 const labels = ['buyer','slot'].filter(id => {
   const label = document.querySelector('label[for="'+id+'"]');
   return label && label.getBoundingClientRect().height > 0 && label.innerText.trim();
 }).length;
 return {
   overflow_px: document.documentElement.scrollWidth - innerWidth,
   viewport_px: innerWidth,
   fully_visible_nav: visibleNav,
   labelled_checkout_fields: labels,
   dcl_ms: nav.domContentLoadedEventEnd,
   transfer_bytes: nav.transferSize + resources.reduce((a,x)=>a+x.transferSize,0),
   resources: resources.length + 1,
 };
}"""

def capture(browser, origin, variant, width, height):
    context = browser.new_context(viewport={"width":width,"height":height}, locale="ru-RU", reduced_motion="reduce")
    page = context.new_page()
    open_store(page, origin, variant)
    page.screenshot(path=str(EVIDENCE / f"{variant}-{width}.png"), animations="disabled")
    context.close()

def delivery_steps(page, legacy):
    click_count = 0
    def click(selector):
        nonlocal click_count
        page.locator(selector).click()
        click_count += 1
    click('button[data-add="nord"]')
    click("#nav-basket")
    if legacy:
        click("#next")
        click('#checkout-delivery input[value="courier"]')
        expect(page.locator("#confirm-total")).to_contain_text("290 ₽")
    else:
        click('#basket-delivery input[value="courier"]')
        expect(page.locator("#shipping")).to_have_text("290 ₽")
    return click_count

def measure(browser, origin):
    results = {}
    for variant in ["before", "after"]:
        samples = []
        for _ in range(SAMPLES):
            context = browser.new_context(viewport={"width":WIDTH,"height":HEIGHT}, locale="ru-RU", reduced_motion="reduce", service_workers="block")
            page = context.new_page()
            open_store(page, origin, variant)
            result = page.evaluate(ENGINE_METRICS)
            assert result["dcl_ms"] > 0 and result["transfer_bytes"] > 0, result
            samples.append(result)
            if len(samples) == 1:
                clicks = delivery_steps(page, legacy=variant == "before")
                if variant == "after":
                    page.locator("#next").click()
                    page.locator("#submit").click()
                    expect(page.locator("#buyer-error")).to_be_visible()
                    page.locator("#checkout").screenshot(path=str(EVIDENCE / "validation-mobile.png"), animations="disabled")
                    page.locator("#buyer").fill("DEMO")
                    page.locator("#slot").select_option("pm")
                    page.locator("#submit").click()
                    expect(page.get_by_role("heading", name="Тестовый заказ создан")).to_be_visible()
                    page.locator(".purchase").screenshot(path=str(EVIDENCE / "checkout-mobile.png"), animations="disabled")
            context.close()
        first = samples[0]
        results[variant] = {key: first[key] for key in ["viewport_px","overflow_px","fully_visible_nav","labelled_checkout_fields","resources"]}
        results[variant].update(
            transfer_kib=round(median([x["transfer_bytes"] for x in samples])/1024, 2),
            dcl_median_ms=round(median([x["dcl_ms"] for x in samples]), 1),
            delivery_clicks=clicks, runs=samples,
        )
        capture(browser, origin, variant, WIDTH, HEIGHT)
        capture(browser, origin, variant, 1280, 850)
    browser_version = browser.version
    results["condition"] = f"Chromium {browser_version}, {WIDTH}×{HEIGHT} CSS px, локальный HTTP, {SAMPLES} новых контекстов на вариант, без ограничения CPU/сети. Нажатия: от витрины с пустой корзиной до цены курьера для одной пачки."
    results["timestamp_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return results

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--no-studio", action="store_true", help="Skip screenshot of the audit workspace.")
    args = cli.parse_args()
    EVIDENCE.mkdir(exist_ok=True)
    with serve() as origin, sync_playwright() as playwright:
        browser = launch(playwright)
        results = measure(browser, origin)
        (EVIDENCE/"measurements.json").write_text(json.dumps(results, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        if not args.no_studio:
            context = browser.new_context(viewport={"width":1440,"height":940}, locale="ru-RU", reduced_motion="reduce")
            page = context.new_page()
            page.goto(origin+"/", wait_until="networkidle")
            expect(page.locator("#results tr")).to_have_count(6)
            page.screenshot(path=str(EVIDENCE/"studio-desktop.png"), animations="disabled")
            page.locator("#lab").scroll_into_view_if_needed()
            page.locator("#lab").screenshot(path=str(EVIDENCE/"comparison-desktop.png"), animations="disabled")
            context.close()
        browser.close()
    print(results["condition"])
    for variant in ["before","after"]:
        print(variant, {k:v for k,v in results[variant].items() if k != "runs"})
