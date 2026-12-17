const $ = (id) => document.getElementById(id);
async function load() {
  const mails = await (await fetch("/api/mail/inbox")).json();
  $("inbox").innerHTML = mails.map((m) => `<div class="item" data-id="${m.id}"><strong>${m.subject}</strong> from ${m.from} <span class="muted">${m.date}</span><p>${m.body}</p><button data-archive="${m.id}">{{label:archive}}</button></div>`).join("");
}
document.addEventListener("click", async (e) => {
  if (e.target.dataset && e.target.dataset.archive) {
    await fetch("/api/mail/archive", { method: "POST", body: JSON.stringify({ id: e.target.dataset.archive }) });
    $("msg").textContent = "Archived"; load();
  }
});
$("compose").addEventListener("submit", async (e) => {
  e.preventDefault();
  const r = await (await fetch("/api/mail/send", { method: "POST", body: JSON.stringify({ to: $("to").value, subject: $("subject").value, body: $("body").value }) })).json();
  $("msg").textContent = r.error ? r.error : "Message sent";
});
load();
