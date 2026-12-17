const $ = (id) => document.getElementById(id);
const say = (t) => ($("msg").textContent = t);
let chosen = null;
$("search").addEventListener("submit", async (e) => {
  e.preventDefault();
  const q = new URLSearchParams({ from: $("from").value, to: $("to").value, date: $("date").value });
  const rows = await (await fetch("/api/flights/search?" + q)).json();
  $("results").innerHTML = rows.length ? rows.map((f) => `<div class="item"><strong>${f.id}</strong> ${f.from} to ${f.to} ${f.date} ${f.depart} - $${f.price} - ${f.stops === 0 ? "direct" : f.stops + " stop"} <button data-pick="${f.id}">Select</button></div>`).join("") : "No flights found";
});
document.addEventListener("click", (e) => {
  if (e.target.dataset && e.target.dataset.pick) { chosen = e.target.dataset.pick; $("passenger").hidden = false; say("Selected " + chosen); }
});
$("passenger").addEventListener("submit", async (e) => {
  e.preventDefault();
  const r = await (await fetch("/api/flights/book", { method: "POST", body: JSON.stringify({ flight_id: chosen, passenger: $("name").value, bags: Number($("bags").value) }) })).json();
  say(r.error ? r.error : `Booked ${r.flight_id} for ${r.passenger}`);
});
