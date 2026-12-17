from pathlib import Path
import os
import unittest

from playwright.sync_api import expect, sync_playwright
from tools.harness import EVIDENCE, launch, open_store, serve

class BrowserFlows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = __import__("contextlib").ExitStack()
        cls.origin = cls.stack.enter_context(serve())
        cls.playwright = cls.stack.enter_context(sync_playwright())
        cls.browser = launch(cls.playwright, os.environ.get("SITEUX_BROWSER", "chromium"))
        cls.stack.callback(cls.browser.close)
        cls.addClassCleanup(cls.stack.close)

    def setUp(self):
        self.context = self.browser.new_context(
            viewport={"width": 390, "height": 844}, reduced_motion="reduce",
            service_workers="block", locale="ru-RU",
        )
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()

    def open(self, variant="after"):
        open_store(self.page, self.origin, variant)

    def add(self, product="nord", count=1):
        for _ in range(count):
            self.page.locator(f'button[data-add="{product}"]').click()

    def test_mobile_navigation_fixed_baseline_is_intentional(self):
        for variant in ["before", "after"]:
            with self.subTest(variant=variant):
                self.open(variant)
                result = self.page.evaluate("""() => ({
                  overflow: document.documentElement.scrollWidth - innerWidth,
                  count: [...document.querySelectorAll('header nav a')].filter(a => {const r=a.getBoundingClientRect();return r.left >= 0 && r.right <= innerWidth;}).length
                })""")
                if variant == "before":
                    self.assertGreaterEqual(result["overflow"], 450)
                    self.assertLess(result["count"], 3)
                else:
                    self.assertEqual(result, {"overflow": 0, "count": 3})
                    self.page.get_by_role("link", name="Доставка", exact=True).click()
                    expect(self.page).to_have_url(self.origin + "/store.html?v=after#delivery")

    def test_studio_compare_filter_narrow_at_all_widths(self):
        for width in [320, 390, 768, 1440]:
            self.page.set_viewport_size({"width":width, "height":880})
            self.page.goto(self.origin + "/")
            expect(self.page.locator("#results tr")).to_have_count(6)
            self.assertEqual(self.page.evaluate("document.documentElement.scrollWidth"), width)
        self.page.get_by_role("button", name="После", exact=True).click()
        expect(self.page.locator('[data-pane="before"]')).to_be_hidden()
        expect(self.page.locator('[data-pane="after"]')).to_be_visible()
        self.page.get_by_role("button", name="Телефон · 390").click()
        self.assertLessEqual(self.page.locator('[data-pane="after"] iframe').bounding_box()["width"], 400)
        self.page.locator("#priority").select_option("p1")
        expect(self.page.locator("article[data-priority]:visible")).to_have_count(2)
        self.page.get_by_role("button", name="Рядом", exact=True).click()
        expect(self.page.locator('[data-pane="before"]')).to_be_visible()

    def test_filter_quantity_delivery_cost_and_free_threshold(self):
        self.open()
        self.page.get_by_label("Как завариваете?").select_option("filter")
        expect(self.page.locator("article.product")).to_have_count(2)
        self.add("maya")
        expect(self.page.locator("#catalog-feedback")).to_contain_text("Маяк добавлен")
        self.page.locator("#nav-basket").click()
        self.page.locator('#basket-delivery input[value="courier"]').check()
        expect(self.page.locator("#total")).to_have_text("1 580 ₽")
        self.page.get_by_role("button", name="Увеличить количество: Маяк").click()
        expect(self.page.locator("#shipping")).to_have_text("0 ₽")
        expect(self.page.locator("#total")).to_have_text("2 580 ₽")
        self.page.get_by_role("button", name="Уменьшить количество: Маяк").click()
        expect(self.page.locator("#shipping")).to_have_text("290 ₽")
        expect(self.page.locator("#total")).to_have_text("1 580 ₽")
        self.page.get_by_role("button", name="Удалить: Маяк").click()
        expect(self.page.locator("#empty")).to_be_visible()
        expect(self.page.locator("#submit")).to_be_disabled()

    def test_checkout_validation_prevents_data_leaving_and_resets_cart(self):
        requests = []
        errors = []
        self.context.on("request", lambda value: requests.append(value.url))
        self.page.on("pageerror", lambda value: errors.append(str(value)))
        self.open()
        expect(self.page.locator("#submit")).to_be_disabled()
        self.add()
        self.page.get_by_role("link", name="Перейти к оформлению").click()
        expect(self.page.locator("#checkout-title")).to_be_focused()
        self.page.get_by_role("button", name="Подтвердить демо-заказ").click()
        expect(self.page.locator("#buyer")).to_be_focused()
        expect(self.page.locator("#slot-error")).to_be_visible()
        self.page.get_by_label("Код покупателя").fill("demo")
        self.page.get_by_label("Интервал получения").select_option("pm")
        self.page.get_by_role("button", name="Подтвердить демо-заказ").click()
        expect(self.page.get_by_role("heading", name="Тестовый заказ создан")).to_be_focused()
        expect(self.page.locator("#receipt")).to_contain_text("1 090 ₽")
        expect(self.page.locator("#empty")).to_be_visible()
        self.assertTrue(requests)
        self.assertTrue(all(url.startswith(self.origin+"/") for url in requests), requests)
        self.assertFalse(errors)
        self.assertEqual(self.page.evaluate("JSON.parse(sessionStorage.getItem('siteux.v1.after')).cart"), {})
        self.assertFalse(self.page.evaluate("sessionStorage.getItem('siteux.v1.after').includes('demo')"))

    def test_baseline_journey_is_functional_and_has_late_cost(self):
        self.open("before")
        self.add()
        expect(self.page.locator("#shipping-line")).to_be_hidden()
        self.page.locator("#next").click()
        self.page.locator('#checkout-delivery input[value="courier"]').check()
        expect(self.page.locator("#confirm-total")).to_contain_text("1 380 ₽")
        self.page.locator("#buyer").fill("DEMO")
        self.page.locator("#slot").select_option("am")
        self.page.locator("#submit").click()
        expect(self.page.locator("#receipt")).to_contain_text("1 380 ₽")

    def test_cart_bound_isolated_version_and_recovers_corrupt_state(self):
        self.open()
        self.page.evaluate("""sessionStorage.setItem("siteux.v1.after", JSON.stringify({cart:{nord: 15, maya: -3, unknown: 600, kosa: 999}}));""")
        self.page.reload()
        expect(self.page.locator("#top-count")).to_have_text("35")
        self.add("kosa")
        expect(self.page.locator("#top-count")).to_have_text("35")
        expect(self.page.locator("#catalog-feedback")).to_contain_text("максимум 20")
        self.open("before")
        expect(self.page.locator("#top-count")).to_have_text("0")
        self.open()
        self.page.evaluate("sessionStorage.setItem('siteux.v1.after', 'invalid')")
        self.page.reload()
        expect(self.page.locator("#top-count")).to_have_text("0")

    def test_studio_reset_clears_both_carts_and_no_external_assets(self):
        requests = []
        self.context.on("request", lambda value: requests.append(value.url))
        self.page.goto(self.origin + "/")
        before = self.page.frame_locator('[data-pane="before"] iframe')
        after = self.page.frame_locator('[data-pane="after"] iframe')
        for view in (before, after):
            view.locator("button[data-add=nord]").click()
            expect(view.locator("#top-count")).to_have_text("1")
        self.page.get_by_role("button", name="Сбросить демо").click()
        for view in (before, after):
            expect(view.locator("#top-count")).to_have_text("0")
        expect(self.page.locator("#studio-status")).to_contain_text("очищены")
        self.assertTrue(all(url.startswith(self.origin+"/") for url in requests), requests)

    def test_permanent_labels_and_report_download(self):
        self.open()
        for identifier in ("buyer", "slot"):
            expect(self.page.locator(f'label[for="{identifier}"]')).to_be_visible()
        self.assertGreater((EVIDENCE / "client-report.pdf").stat().st_size, 20000)
        asset = self.page.request.get(self.origin+"/evidence/client-report.pdf")
        self.assertTrue(asset.ok)
        self.assertTrue(asset.body().startswith(b"%PDF-"))

if __name__ == "__main__":
    unittest.main()
