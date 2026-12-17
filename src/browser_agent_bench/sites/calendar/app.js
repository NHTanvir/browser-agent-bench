const $ = (id) => document.getElementById(id);
async function load() {
  const events = await (await fetch("/api/calendar/events")).json();
  $("events").innerHTML = events.map((e) => `<div class="item"><strong>${e.title}</strong> ${e.date} ${e.time} (${e.minutes} min) <button data-del="${e.id}">{{label:delete}}</button></div>`).join("");
}
document.addEventListener("click", async (e) => {
  if (e.target.dataset && e.target.dataset.del) {
    await fetch("/api/calendar/delete", { method: "POST", body: JSON.stringify({ id: e.target.dataset.del }) });
    $("msg").textContent = "Deleted"; load();
  }
});
$("add").addEventListener("submit", async (e) => {
  e.preventDefault();
  const r = await (await fetch("/api/calendar/add", { method: "POST", body: JSON.stringify({ title: $("title").value, date: $("date").value, time: $("time").value, minutes: Number($("minutes").value) }) })).json();
  $("msg").textContent = r.error ? r.error : "Event added"; load();
});
load();
