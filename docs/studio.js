"use strict";

const frames = document.querySelector("#frames");
const sizes = [...document.querySelectorAll("[data-size]")];
const variants = [...document.querySelectorAll("[data-variant]")];
const statusNode = document.querySelector("#studio-status");
let variant = "split";

for (const button of variants) {
  button.addEventListener("click", () => {
    variant = button.dataset.variant;
    variants.forEach((item) => item.setAttribute("aria-pressed", String(item === button)));
    frames.classList.toggle("single", variant !== "split");
    frames.querySelectorAll("[data-pane]").forEach((pane) => { pane.hidden = variant !== "split" && pane.dataset.pane !== variant; });
  });
}
for (const button of sizes) {
  button.addEventListener("click", () => {
    sizes.forEach((item) => item.setAttribute("aria-pressed", String(item === button)));
    frames.classList.toggle("phone", button.dataset.size === "phone");
  });
}

document.querySelector("#reset").addEventListener("click", () => {
  for (const version of ["before", "after"]) {
    try { sessionStorage.removeItem("siteux.v1." + version); } catch { /* browser storage disabled */ }
    const iframe = document.querySelector(`[data-pane="${version}"] iframe`);
    iframe.src = "store.html?v=" + version;
  }
  statusNode.textContent = "Корзины обеих версий очищены.";
});

document.querySelector("#priority").addEventListener("change", (event) => {
  const priority = event.target.value;
  document.querySelectorAll("article[data-priority]").forEach((item) => { item.hidden = priority !== "all" && item.dataset.priority !== priority; });
});

async function renderMeasurements() {
  const result = await fetch("evidence/measurements.json");
  if (!result.ok) throw new Error("Cannot load measurements");
  const {before, after, condition} = await result.json();
  const metrics = [
    ["Горизонтальный выход за экран", "overflow_px", " px"],
    ["Ссылки из шапки полностью в пределах экрана", "fully_visible_nav", " из 3"],
    ["Поля с постоянными метками в оформлении", "labelled_checkout_fields", " из 2"],
    ["Нажатия до цены курьерской доставки", "delivery_clicks", ""],
    ["Сетевой объём ресурсов, transferSize", "transfer_kib", " KiB"],
    ["DOM готов, медиана холодных запусков", "dcl_median_ms", " мс"],
  ];
  for (const [label, key, units] of metrics) {
    const row = document.createElement("tr");
    const header = document.createElement("th");
    header.scope = "row";
    header.textContent = label;
    row.append(header);
    for (const value of [before[key], after[key]]) {
      const field = document.createElement("td");
      field.textContent = new Intl.NumberFormat("ru-RU").format(value) + units;
      row.append(field);
    }
    document.querySelector("#results").append(row);
  }
  document.querySelector("#method").textContent = condition;
}

renderMeasurements().catch(() => { document.querySelector("#method").textContent = "В браузере нет доступа к файлу замеров. Откройте скачиваемый отчёт или запустите демо через HTTP."; });
