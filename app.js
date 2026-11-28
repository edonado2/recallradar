const ALLERGENS = ["milk", "egg", "peanut", "tree nut", "wheat", "soy", "fish", "shellfish", "sesame"];
const KEY = "recallradar-profile";
const TERMINAL = new Set(["Terminated", "Completed"]);
let rows = [];

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s || "").replace(/[&<>"']/g, (c) => (
  { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
));

function loadProfile() {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY));
    if (saved && Array.isArray(saved.allergens)) return saved;
  } catch (_) { /* corrupt local data, use defaults */ }
  return { name: "My profile", allergens: [], keywords: [], state: "" };
}

function saveProfile() {
  const profile = {
    name: $("p-name").value.trim() || "My profile",
    allergens: [...document.querySelectorAll("#p-allergens input:checked")].map((el) => el.value),
    keywords: $("p-keywords").value.split(",").map((s) => s.trim()).filter(Boolean),
    state: $("p-state").value.trim().toUpperCase(),
  };
  localStorage.setItem(KEY, JSON.stringify(profile));
  $("p-saved").hidden = false;
  renderAlerts();
}

function matching(row, profile) {
  if (TERMINAL.has(row.status)) return null;
  const text = `${row.reason_for_recall} ${row.product_description}`.toLowerCase();
  if (!text.includes("undeclared")) return null;
  const found = ALLERGENS.filter((a) => text.includes(a) || (a === "tree nut" && /almond|cashew|walnut|pecan|pistachio|hazelnut|macadamia/.test(text)));
  const hit = found.filter((a) => profile.allergens.includes(a));
  if (!hit.length) return null;
  const hay = `${row.product_description} ${row.recalling_firm}`.toLowerCase();
  const kw = profile.keywords.filter((k) => hay.includes(k.toLowerCase()));
  if (profile.keywords.length && !kw.length) return null;
  if (profile.state && !`${row.state} ${row.distribution_pattern}`.toUpperCase().includes(profile.state)) return null;
  return `Undeclared ${hit.join(", ")}`;
}

function renderResults() {
  const q = $("q").value.trim().toLowerCase();
  const allergen = $("allergen").value;
  const state = $("state").value.trim().toUpperCase();
  const filtered = rows.filter((r) => {
    if (q && !`${r.product_description} ${r.recalling_firm}`.toLowerCase().includes(q)) return false;
    if (allergen && !(r.allergens || "").split(",").includes(allergen)) return false;
    if (state && !`${r.state} ${r.distribution_pattern}`.toUpperCase().includes(state)) return false;
    return true;
  });
  $("count").textContent = `${filtered.length} recall${filtered.length === 1 ? "" : "s"} found`;
  $("results").innerHTML = filtered.slice(0, 100).map((r) => `<tr>
    <td class="date">${esc(r.recall_initiation_date)}</td>
    <td>${esc(r.product_description.slice(0, 110))}${r.product_description.length > 110 ? "…" : ""}</td>
    <td>${esc(r.recalling_firm.slice(0, 40))}</td>
    <td>${esc(r.allergens || "—")}</td>
    <td>${esc(r.state || "—")}</td></tr>`).join("") ||
    `<tr><td colspan="5" class="empty">No recalls match those filters.</td></tr>`;
}

function renderAlerts() {
  const profile = loadProfile();
  const alerts = rows.map((r) => ({ row: r, why: matching(r, profile) })).filter((x) => x.why);
  $("a-summary").textContent = `${profile.name} · ${alerts.length} matching recall${alerts.length === 1 ? "" : "s"}`;
  $("a-list").innerHTML = alerts.map(({ row: r, why }) => `<article class="alert">
    <div class="alert-top"><span class="badge">${esc(r.classification || "Unclassified")}</span><span class="date">${esc(r.recall_initiation_date)}</span></div>
    <h3>${esc(r.product_description)}</h3>
    <p class="why">${esc(why)}</p>
    <p class="meta">Recalled by ${esc(r.recalling_firm)} · ${esc(r.reason_for_recall.slice(0, 180))}</p>
    <p class="meta">Recall ${esc(r.recall_number)} · ${esc(r.distribution_pattern)}</p>
  </article>`).join("") ||
    `<p class="empty">No current matches. Add allergens in <a href="#" data-tab="profile">your profile</a>.</p>`;
  document.querySelectorAll("[data-tab]").forEach((el) => el.addEventListener("click", showTab));
}

function showTab(event) {
  event.preventDefault();
  const tab = event.currentTarget.dataset.tab;
  ["search", "profile", "alerts"].forEach((name) => {
    const section = $("tab-" + name);
    if (section) section.hidden = name !== tab;
  });
  if (tab === "alerts") renderAlerts();
}

async function init() {
  const profile = loadProfile();
  $("allergen").innerHTML = `<option value="">Any allergen</option>` +
    ALLERGENS.map((a) => `<option value="${a}">${a.replace(/\b\w/g, (c) => c.toUpperCase())}</option>`).join("");
  $("p-allergens").innerHTML = ALLERGENS.map((a) => `<label class="check">
    <input type="checkbox" value="${a}" ${profile.allergens.includes(a) ? "checked" : ""}> ${a.replace(/\b\w/g, (c) => c.toUpperCase())}
  </label>`).join("");
  $("p-name").value = profile.name;
  $("p-keywords").value = profile.keywords.join(", ");
  $("p-state").value = profile.state;
  $("p-save").addEventListener("click", saveProfile);
  $("filters").addEventListener("submit", (e) => { e.preventDefault(); renderResults(); });
  ["q", "allergen", "state"].forEach((id) => $(id).addEventListener("input", renderResults));
  document.querySelectorAll("[data-tab]").forEach((el) => el.addEventListener("click", showTab));
  try {
    const response = await fetch("data.json");
    rows = await response.json();
    renderResults();
    renderAlerts();
  } catch (error) {
    $("count").textContent = "Could not load recall data.";
    console.error(error);
  }
}

init();
