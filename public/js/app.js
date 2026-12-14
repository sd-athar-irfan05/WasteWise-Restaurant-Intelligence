/* WasteWise shared client helpers */
const C = {cy: "#22D3EE", gr: "#34D399", am: "#F59E0B", rd: "#F87171", mu: "#94A3B8", line: "#243449"};
const PALETTE = [C.cy, C.gr, C.am, C.rd, "#64748B"];
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
const inr = n => "₹" + Number(n).toLocaleString("en-IN", {maximumFractionDigits: 0});
const num = (n, d = 1) => Number(n).toLocaleString("en-IN", {maximumFractionDigits: d});
const CSRF = document.querySelector('meta[name="csrf"]')?.content;

if (window.Chart) {
  Chart.defaults.color = C.mu; Chart.defaults.font.family = "'Plus Jakarta Sans', sans-serif";
  Chart.defaults.borderColor = C.line; Chart.defaults.maintainAspectRatio = false;
  Chart.defaults.animation = reduceMotion ? false : {duration: 700};
  Chart.defaults.plugins.tooltip.backgroundColor = "#0B1220"; Chart.defaults.plugins.tooltip.padding = 10;
}
const charts = {};
function draw(id, cfg) {
  const canvas = document.getElementById(id);
  if (!canvas) return;
  const box = canvas.parentElement;
  charts[id]?.destroy();
  delete charts[id];
  const values = (cfg.data.datasets || []).flatMap(dataset => dataset.data || []);
  const hasData = values.some(value => Number.isFinite(Number(value)) && Number(value) !== 0);
  let empty = box.querySelector(".chart-empty");
  if (!hasData) {
    canvas.hidden = true;
    if (!empty) {
      empty = document.createElement("div");
      empty.className = "chart-empty";
      empty.textContent = "No data for these filters.";
      box.appendChild(empty);
    }
    return;
  }
  empty?.remove();
  canvas.hidden = false;
  charts[id] = new Chart(canvas, cfg);
}
const money = {callbacks: {label: c => ` ${c.dataset.label || c.label}: ${inr(c.parsed.y ?? c.parsed.x ?? c.parsed)}`}};
const lineCfg = (d, label, color, fmt = inr, fill = false) => ({type: "line", data: {labels: d.labels, datasets: [{label, data: d.values, borderColor: color,
  backgroundColor: color + "33", fill, tension: .3, pointRadius: d.values.length > 60 ? 0 : 3, borderWidth: 2}]},
  options: {interaction: {mode: "index", intersect: false}, plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => ` ${label}: ${fmt(c.parsed.y)}`}}},
  scales: {y: {beginAtZero: true, ticks: {callback: v => fmt(v)}}, x: {ticks: {maxTicksLimit: 8}, grid: {display: false}}}}});
const donutCfg = (d, fmt = inr) => ({type: "doughnut", data: {labels: d.labels, datasets: [{data: d.values, backgroundColor: PALETTE, borderColor: "#172438", borderWidth: 3}]},
  options: {cutout: "62%", plugins: {legend: {position: "bottom", labels: {boxWidth: 10}}, tooltip: {callbacks: {label: c => ` ${c.label}: ${fmt(c.parsed)}`}}}}});
const barCfg = (d, label, color, fmt = inr, horizontal = false) => ({type: "bar", data: {labels: d.labels, datasets: [{label, data: d.values, backgroundColor: color, borderRadius: 6}]},
  options: {indexAxis: horizontal ? "y" : "x", plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => ` ${label}: ${fmt(horizontal ? c.parsed.x : c.parsed.y)}`}}},
  scales: {[horizontal ? "x" : "y"]: {beginAtZero: true, ticks: {callback: v => fmt(v)}}, [horizontal ? "y" : "x"]: {grid: {display: false}}}}});

function countUp(el, to, fmt) {
  if (reduceMotion) { el.textContent = fmt(to); return; }
  const t0 = performance.now(), dur = 900;
  (function step(t) { const p = Math.min(1, (t - t0) / dur); el.textContent = fmt(to * (1 - Math.pow(1 - p, 3))); if (p < 1) requestAnimationFrame(step); })(t0);
}
function toast(msg, type = "info") {
  const wrap = document.getElementById("toasts"), el = document.createElement("div");
  el.className = "ww-toast " + type; el.setAttribute("role", "status"); el.textContent = msg; wrap.appendChild(el);
  setTimeout(() => el.remove(), 4000);
}
async function api(url, params, options = {}) {
  const r = await fetch(url + (params ? "?" + params : ""), {headers: {Accept: "application/json"}, ...options});
  if (r.status === 401) { location.href = "/login"; return; }
  if (!r.ok) { toast("Could not load data. Try again.", "danger"); throw new Error(r.status); }
  return r.json();
}
const $ = id => document.getElementById(id);

/* Filter bar: loads meta, sets default dates, calls onChange(URLSearchParams) */
async function initFilters(onChange) {
  const bar = $("filters"); if (!bar) return;
  const meta = await api("/api/meta"); window.META = meta;
  const cat = $("f-category"), item = $("f-item");
  meta.categories.forEach(c => cat.add(new Option(c, c)));
  const fillItems = () => { item.length = 1; meta.items.filter(i => !cat.value || i.category === cat.value).forEach(i => item.add(new Option(i.name, i.id))); };
  fillItems();
  const setRange = days => { const end = new Date(meta.max); const start = new Date(end); start.setDate(end.getDate() - days + 1);
    $("f-start").value = (start < new Date(meta.min) ? new Date(meta.min) : start).toISOString().slice(0, 10); $("f-end").value = meta.max; };
  setRange(90);
  const params = () => new URLSearchParams({start: $("f-start").value, end: $("f-end").value, category: cat.value, item_id: item.value});
  window.currentParams = params;
  bar.querySelectorAll("input,select").forEach(e => e.addEventListener("change", () => { if (e === cat) fillItems(); onChange(params()); }));
  bar.querySelectorAll("[data-range]").forEach(b => b.addEventListener("click", () => { setRange(+b.dataset.range); onChange(params()); }));
  $("f-reset").addEventListener("click", () => { cat.value = ""; fillItems(); item.value = ""; setRange(90); onChange(params()); toast("Filters reset", "success"); });
  onChange(params());
}
function setKpi(key, value, fmt, change, inverse = false) {
  const card = document.querySelector(`[data-k="${key}"]`); if (!card) return;
  card.classList.remove("skeleton"); countUp(card.querySelector(".val"), value, fmt);
  const c = card.querySelector(".chg");
  if (change == null) { c.className = "chg na"; c.textContent = "No comparison available"; return; }
  const good = inverse ? change <= 0 : change >= 0;
  c.className = "chg " + (good ? "good" : "bad"); c.textContent = `${change >= 0 ? "▲" : "▼"} ${Math.abs(change)}% vs previous period`;
}
function setLoading(loading = true) { document.querySelectorAll(".kpi").forEach(k => k.classList.toggle("skeleton", loading)); }

document.addEventListener("DOMContentLoaded", () => {
  setTimeout(() => $("loader")?.classList.add("done"), 250);
  $("menu-toggle")?.addEventListener("click", () => { innerWidth < 992 ? document.body.classList.toggle("nav-open") : document.body.classList.toggle("collapsed"); });
  document.querySelectorAll("[data-flash]").forEach(f => toast(f.dataset.flash, f.dataset.type));
  const bell = $("bell-list");
  if (bell) api("/api/recommendations").then(recs => {
    const urgent = recs.filter(r => r.priority === "High");
    if (urgent.length) { $("bell-count").textContent = urgent.length; $("bell-count").hidden = false; }
    bell.innerHTML = urgent.length ? urgent.slice(0, 5).map(r => `<li><a class="dropdown-item text-wrap" href="/recommendations">${r.title}</a></li>`).join("") : '<li class="dropdown-item text-muted">No urgent alerts</li>';
  }).catch(() => {});
});
