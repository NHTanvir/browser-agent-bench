const $ = (id) => document.getElementById(id);
const api = async (p, body) => (await fetch("/api/shop/" + p, body ? { method: "POST", body: JSON.stringify(body) } : {})).json();
const say = (t) => ($("msg").textContent = t);
async function load() {
  const [products, meta, cart] = await Promise.all([api("products"), api("meta"), api("cart")]);
  $("products").innerHTML = products.map((p) => `<div class="item" data-sku="${p.sku}"><strong>${p.name}</strong> $${p.price.toFixed(2)}${p.note ? `<p class="muted">${p.note}</p>` : ""} <button data-add="${p.sku}">{{label:add}}</button></div>`).join("");
  $("address").innerHTML = Object.entries(meta.addresses).map(([k, v]) => `<option value="${k}">${k}: ${v}</option>`).join("");
  $("shipping").innerHTML = Object.entries(meta.shipping).map(([k, v], i) => `<label><input type="radio" name="shipping" value="${k}"${i === 0 ? " checked" : ""}> ${k} ($${v.toFixed(2)})</label>`).join("");
  const names = Object.fromEntries(products.map((p) => [p.sku, p.name]));
  $("cart").textContent = Object.keys(cart).length ? Object.entries(cart).map(([s, n]) => `${n} x ${names[s]}`).join(", ") : "empty";
}
document.addEventListener("click", async (e) => {
  const sku = e.target.dataset && e.target.dataset.add;
  if (sku) { await api("cart", { sku, qty: 1 }); say("Added to cart"); load(); }
  if (e.target.id === "place") {
    const shipping = document.querySelector("input[name=shipping]:checked").value;
    const r = await api("order", { address: $("address").value, shipping });
    say(r.error ? r.error : `Order placed: total $${r.total.toFixed(2)}`); load();
  }
});
load();
