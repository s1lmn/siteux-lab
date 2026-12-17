"use strict";

const legacy = new URLSearchParams(location.search).get("v") === "before";
const key = "siteux.v1." + (legacy ? "before" : "after");
const MAX_QTY = 20;
const formats = new Intl.NumberFormat("ru-RU");
const money = (value) => formats.format(value) + " ₽";
const catalog = [
  { id: "nord", title: "Северный сад", method: "filter", tasting: "Смородина, красное яблоко", price: 1090, img: "nord" },
  { id: "breg", title: "Тёплый берег", method: "espresso", tasting: "Какао, жареный фундук", price: 960, img: "breg" },
  { id: "maya", title: "Маяк", method: "filter", tasting: "Абрикос, чёрный чай", price: 1290, img: "maya" },
  { id: "kosa", title: "Песчаная коса", method: "espresso", tasting: "Карамель, цедра апельсина", price: 1120, img: "kosa" },
];
const byId = Object.fromEntries(catalog.map((p) => [p.id, p]));
const node = (id) => document.getElementById(id);
const show = (element, yes) => { element.hidden = !yes; };
function make(tag, label, name) {
  const item = document.createElement(tag);
  if (label) item.textContent = label;
  if (name) item.className = name;
  return item;
}

if (legacy) {
  document.body.classList.add("legacy");
  node("nav-catalog").textContent = "Витрина";
  node("nav-delivery").textContent = "Информация";
  node("hero-cta").textContent = "Смотреть";
  node("hero-cta").classList.add("hero-cta");
  node("next").textContent = "Далее";
  node("submit").textContent = "Готово";
  show(node("basket-delivery"), false);
  show(node("shipping-line"), false);
  show(node("checkout-delivery"), true);
  node("slot").options[0].textContent = "Интервал";
}

let cart = Object.create(null);
let delivery = "pickup";
try {
  const data = JSON.parse(sessionStorage.getItem(key) || "{}");
  if (data?.delivery === "courier") delivery = "courier";
  for (const product of catalog) {
    const quantity = data?.cart?.[product.id];
    if (Number.isInteger(quantity) && quantity > 0) cart[product.id] = Math.min(quantity, MAX_QTY);
  }
} catch { /* malformed or storage blocked: a fresh cart */ }

function save() {
  try { sessionStorage.setItem(key, JSON.stringify({ cart, delivery })); } catch { /* cart remains interactive without storage */ }
}
function totals() {
  let subtotal = 0;
  let quantity = 0;
  for (const id of Object.keys(cart)) {
    subtotal += byId[id].price * cart[id];
    quantity += cart[id];
  }
  return { subtotal, quantity, shipping: subtotal && subtotal < 2500 && delivery === "courier" ? 290 : 0 };
}
function increment(id, by) {
  if (!Object.hasOwn(byId, id)) return;
  const value = Math.max(0, Math.min(MAX_QTY, (cart[id] || 0) + by));
  if (value) cart[id] = value;
  else delete cart[id];
  save();
}

function renderCatalog() {
  const filter = node("brew").value;
  const list = catalog.filter((item) => filter === "all" || item.method === filter);
  const elements = list.map((product) => {
    const item = make("article", "", "product");
    item.setAttribute("data-product", product.id);
    const image = make("img");
    image.src = "art/" + product.img + ".svg";
    image.alt = "";
    image.width = 360;
    image.height = 270;
    const name = make("h3", product.title);
    const flavour = make("p", product.tasting, "flavour");
    const words = make("p", (product.method === "filter" ? "Фильтр" : "Эспрессо") + " · 250 г", "meta");
    const actions = make("div", "", "actions");
    const add = make("button", legacy ? "+" : "В корзину", "button");
    add.type = "button";
    add.dataset.add = product.id;
    if (!legacy) add.setAttribute("aria-label", "В корзину: " + product.title);
    actions.append(make("strong", money(product.price)), add);
    item.append(image, name, flavour, words, actions);
    return item;
  });
  node("products").replaceChildren(...elements);
  node("catalog-status").textContent = "Найдено: " + elements.length;
}

function quantityButton(action, id, label, accessible) {
  const button = make("button", label, action);
  button.type = "button";
  button.dataset.cart = id;
  button.dataset.action = action;
  button.setAttribute("aria-label", accessible + ": " + byId[id].title);
  return button;
}
function renderCart() {
  const { subtotal, shipping, quantity } = totals();
  node("top-count").textContent = quantity;
  show(node("empty"), !quantity);
  show(node("clear"), !!quantity);
  show(node("order-summary"), !!quantity);
  show(node("confirm-total"), !!quantity);
  node("checkout-fields").disabled = !quantity;
  document.querySelectorAll('input[type="radio"]').forEach((input) => { input.checked = (input.value === delivery); });
  node("subtotal").textContent = money(subtotal);
  node("shipping").textContent = money(shipping);
  node("total").textContent = money(subtotal + (!legacy ? shipping : 0));
  node("confirm-total").textContent = (delivery === "courier" ? "Курьер" : "Самовывоз") + " · " + money(shipping) + ". К оплате в демо: " + money(subtotal + shipping) + ".";
  const elements = Object.entries(cart).map(([id, count]) => {
    const row = make("div", "", "item");
    row.dataset.line = id;
    const desc = make("div", "", "item-name");
    desc.append(make("strong", byId[id].title), make("span", money(byId[id].price * count)));
    const controls = make("div", "", "qty");
    const less = quantityButton("less", id, "−", "Уменьшить количество");
    const more = quantityButton("more", id, "+", "Увеличить количество");
    more.disabled = count >= MAX_QTY;
    const remove = quantityButton("remove", id, "×", "Удалить");
    controls.append(less, make("span", String(count)), more, remove);
    row.append(desc, controls);
    return row;
  });
  node("cart-items").replaceChildren(...elements);
}
function clearErrors() {
  for (const id of ["buyer", "slot"]) {
    node(id).removeAttribute("aria-invalid");
    show(node(id + "-error"), false);
  }
}
function closeReceipt() {
  show(node("confirmation"), false);
  show(node("checkout-form"), true);
}
node("brew").addEventListener("change", renderCatalog);
node("products").addEventListener("click", (event) => {
  const button = event.target.closest("button[data-add]");
  if (!button) return;
  const product = byId[button.dataset.add];
  const capped = (cart[product.id] || 0) >= MAX_QTY;
  increment(product.id, 1);
  closeReceipt();
  renderCart();
  node("catalog-feedback").textContent = capped ? "В демо максимум 20 пачек одного вида." : product.title + " добавлен в корзину.";
});
node("cart-items").addEventListener("click", (event) => {
  const button = event.target.closest("button[data-cart]");
  if (!button) return;
  const { cart: id, action } = button.dataset;
  increment(id, action === "more" ? 1 : action === "less" ? -1 : -MAX_QTY);
  renderCart();
  if (cart[id]) {
    const replacement = [...node("cart-items").querySelectorAll("[data-cart]")].find((item) => item.dataset.cart === id && item.dataset.action === action);
    if (replacement && !replacement.disabled) { replacement.focus(); return; }
    const fallback = [...node("cart-items").querySelectorAll("[data-cart]")].find((item) => item.dataset.cart === id && !item.disabled);
    if (fallback) { fallback.focus(); return; }
  }
  const fallback = node("cart-items").querySelector("button") || node("empty").querySelector("a");
  if (fallback) fallback.focus();
});
node("clear").addEventListener("click", () => {
  cart = Object.create(null);
  delivery = "pickup";
  save();
  renderCart();
  node("empty").querySelector("a").focus();
});
for (const radio of document.querySelectorAll('input[type="radio"]')) {
  radio.addEventListener("change", () => {
    delivery = radio.value === "courier" ? "courier" : "pickup";
    save();
    renderCart();
  });
}
node("next").addEventListener("click", (event) => {
  if (!event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
    requestAnimationFrame(() => { node("checkout-title").focus({preventScroll:true}); });
  }
});
node("checkout-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const { subtotal, quantity, shipping } = totals();
  if (!quantity) return;
  clearErrors();
  const checks = { buyer: node("buyer").value.trim().toUpperCase() === "DEMO", slot: ["am", "pm"].includes(node("slot").value) };
  const failed = Object.keys(checks).filter((id) => !checks[id]);
  if (failed.length) {
    for (const id of failed) { node(id).setAttribute("aria-invalid", "true"); show(node(id + "-error"), true); }
    node(failed[0]).focus();
    return;
  }
  const slot = node("slot").selectedOptions[0].textContent;
  node("receipt").textContent = quantity + " уп. · " + (delivery === "courier" ? "курьер" : "самовывоз") + " · " + money(subtotal + shipping) + " · " + slot;
  cart = Object.create(null);
  delivery = "pickup";
  save();
  node("checkout-form").reset();
  renderCart();
  show(node("checkout-form"), false);
  show(node("confirmation"), true);
  node("confirmation").querySelector("h3").focus();
});
node("restart").addEventListener("click", closeReceipt);

renderCatalog();
renderCart();
