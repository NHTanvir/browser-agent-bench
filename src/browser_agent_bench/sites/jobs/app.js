const $ = (id) => document.getElementById(id);
let job = null;
fetch("/api/jobs/list").then((r) => r.json()).then((jobs) => {
  $("jobs").innerHTML = jobs.map((j) => `<div class="item"><strong>${j.title}</strong> at ${j.company} - ${j.location} <button data-job="${j.id}" data-title="${j.title}">Open</button></div>`).join("");
});
document.addEventListener("click", (e) => {
  if (e.target.dataset && e.target.dataset.job) { job = e.target.dataset.job; $("title").textContent = e.target.dataset.title; $("apply").hidden = false; }
});
$("apply").addEventListener("submit", async (e) => {
  e.preventDefault();
  const r = await (await fetch("/api/jobs/apply", { method: "POST", body: JSON.stringify({ job_id: job, name: $("name").value, email: $("email").value, note: $("note").value }) })).json();
  $("msg").textContent = r.error ? r.error : "Application sent";
});
