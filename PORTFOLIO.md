# Карточка для eloshkarev.ru · SiteUX Lab

- **Название:** SiteUX Lab — аудит пути покупки в интернет-магазине
- **Рубрика:** UX-аудит сайтов · e-commerce · frontend QA
- **Коротко:** Две версии рабочей учебной витрины. Показываю, где мобильная навигация, корзина и скрытая стоимость доставки мешают покупке, и чем проверял исправления.
- **Задача:** Проверить, может ли посетитель выбрать товар с телефона, понять полный итог и завершить оформление.
- **Реализация:** Сделал адаптивную витрину, два отдельных состояния заказа, стенд «до/после», тестовые корзину и оформление. Провёл браузерный аудит навигации, форм, размера ресурсов и доступности. В отчёте дал приоритеты, скриншоты и сценарий перепроверки.
- **Подтверждено в Chromium:** на ширине 390 px горизонтальный выход уменьшился с 476 до 0 px; постоянные метки появились у обоих полей оформления; цена курьера доступна на одно нажатие раньше (4 → 3).
- **Lighthouse:** четыре настоящих отчёта (мобильный и десктоп, до и после). Автоматическая оценка доступности витрины 91 → 100 в обоих пресетах. [Сырые данные и отчёты](docs/evidence/lighthouse/). Полевые метрики не измерялись.
- **Границы:** учебный кейс на вымышленных товарах, без реальных платежей, клиентов и замеров конверсии.
- **Стек:** HTML, CSS, JavaScript, SVG, Playwright, Python, axe-core, Lighthouse, ReportLab, GitHub Actions.
- **Обложка:** [studio-desktop.png](docs/evidence/studio-desktop.png).
- **Галерея:** [до](docs/evidence/before-390.png) · [после](docs/evidence/after-390.png) · [форма](docs/evidence/validation-mobile.png) · [клиентский отчёт](docs/evidence/client-report.pdf).
- **Кнопки:** «Открыть демо» (подключить URL развернутого `docs/` после проверки), «Скачать пример отчёта», «Исходный код» ([GitHub](https://github.com/s1lmn/siteux-lab)).

## English card

**SiteUX Lab — checkout journey audit for an ecommerce website.** Two working storefront variants expose mobile layout and form friction. The case demonstrates a responsive fix, early courier pricing, labeled form controls and browser-based verification. At 390 CSS pixels, horizontal overflow went from 476 to 0; the shipping cost appeared in one fewer click. Four Lighthouse reports cover mobile and desktop before/after. Synthetic demo; not a claim about a client's conversion or field performance.
