// JobPilot in the browser: the board, the job form and the calls to POST /api/analyze.
// Every job and the resume are kept in this browser's localStorage, never on the server.
"use strict";

const STAGES = ["Saved", "Applied", "Interview", "Offer", "Rejected"];
const STAGE_COLOR = { Saved: "--saved", Applied: "--applied", Interview: "--interview", Offer: "--offer", Rejected: "--rejected" };
const FOLLOW_UP_DAYS = 7;
const KEY = "jobpilot.v1";

const $ = (id) => document.getElementById(id);

// ---------- storage (falls back to memory if the browser blocks it) ----------
let memory = { jobs: [], resume: "" };
function load() {
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) memory = { jobs: [], resume: "", ...JSON.parse(raw) };
  } catch { /* private mode or blocked storage: keep working in memory */ }
  return memory;
}
function save() {
  try { localStorage.setItem(KEY, JSON.stringify(memory)); } catch { toast("This browser won't save data. Use Export to keep a copy."); }
}
const state = load();

// ---------- small DOM helper: text always goes in as textContent, never as HTML ----------
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v);
  }
  for (const c of children.flat()) if (c !== null && c !== undefined && c !== false) node.append(c instanceof Node ? c : document.createTextNode(c));
  return node;
}

function toast(text) {
  const t = $("toast");
  t.textContent = text;
  t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (t.hidden = true), 3200);
}

// Dates are local calendar days (yyyy-mm-dd), so "today" matches the user's own clock.
const localDate = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const today = () => localDate(new Date());
const daysSince = (iso) => (iso ? Math.max(0, Math.round((new Date(today() + "T00:00:00") - new Date(iso + "T00:00:00")) / 86400000)) : null);
const pct = (x) => `${Math.round(x * 100)}%`;
const money = (n) => n >= 1000 ? `$${Math.round(n / 1000)}k` : `$${n % 1 ? n.toFixed(2) : n}`;
const newId = () => (crypto.randomUUID ? crypto.randomUUID() : String(Date.now() + Math.random()));

function needsFollowUp(job) {
  const d = daysSince(job.appliedOn);
  return job.status === "Applied" && d !== null && d >= FOLLOW_UP_DAYS && (daysSince(job.statusChangedOn) ?? d) >= FOLLOW_UP_DAYS;
}

// ---------- the API ----------
async function analyze(title, posting) {
  // An absolute path: the page is served at "/" by ASP.NET Core and at "/tracker/" on Hugging Face.
  const response = await fetch("/api/analyze", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ title, posting, resume: state.resume || "" }),
  });
  if (!response.ok) throw new Error(`analysis failed (${response.status})`);
  return response.json();
}

// ---------- stats and insight ----------
function renderStats() {
  const jobs = state.jobs;
  const count = (s) => jobs.filter((j) => j.status === s).length;
  const sent = jobs.filter((j) => j.status !== "Saved").length;
  const heard = count("Interview") + count("Offer");
  const due = jobs.filter(needsFollowUp).length;
  const items = [
    [jobs.length, "jobs tracked"],
    [sent, "applications sent"],
    [count("Interview"), "interviews"],
    [count("Offer"), "offers"],
    [sent ? pct(heard / sent) : "–", "interview rate"],
    [due, `follow-ups due (${FOLLOW_UP_DAYS}+ days)`, due > 0],
  ];
  $("stats").replaceChildren(...items.map(([v, label, alert]) => el("div", { class: alert ? "stat alert" : "stat" }, el("b", { text: String(v) }), el("span", { text: label }))));

  // Which missing skills would unlock the most of the jobs you're still pursuing? A skill counts only
  // when at least two open jobs ask for it; otherwise show the best match and what it still needs.
  const open = jobs.filter((j) => j.status !== "Rejected" && j.analysis?.match);
  const tally = {};
  for (const j of open) for (const s of j.analysis.match.missing) tally[s] = (tally[s] || 0) + 1;
  const repeated = Object.entries(tally).filter(([, n]) => n >= 2).sort((a, b) => b[1] - a[1]).slice(0, 5);
  const insight = $("insight");
  insight.hidden = open.length === 0;
  if (repeated.length) {
    insight.replaceChildren(el("b", { text: "💡 Skills to add next:" }),
      repeated.map(([s, n], i) => `${i ? " · " : ""}${s} (asked by ${n} of your ${open.length} open jobs)`).join(""));
  } else if (open.length) {
    const best = open.reduce((a, b) => (b.analysis.match.score > a.analysis.match.score ? b : a));
    const m = best.analysis.match;
    insight.replaceChildren(el("b", { text: "💡 Best match so far:" }),
      `${best.title}${best.company ? " at " + best.company : ""} (${pct(m.score)} of its skills). `,
      m.missing.length ? `To close the gap, add: ${m.missing.join(", ")}.` : "Your resume covers every skill it asks for.");
  }
}

// ---------- the board ----------
function card(job) {
  const a = job.analysis;
  const chips = [];
  if (a?.family) chips.push(el("span", { class: "chip family", text: a.family.name }));
  if (job.salaryText) chips.push(el("span", { class: "chip", text: `💵 ${job.salaryText}` }));
  if (a?.workMode) chips.push(el("span", { class: "chip", text: a.workMode }));
  if (a?.match) chips.push(el("span", { class: a.match.score >= 0.6 ? "chip good" : "chip", text: `Resume match ${pct(a.match.score)}` }));
  if (needsFollowUp(job)) chips.push(el("span", { class: "chip warn", text: "⏰ Follow up" }));

  const d = daysSince(job.appliedOn);
  const meta = job.status === "Saved" ? `Saved ${daysAgo(daysSince(job.createdOn))}` : d !== null ? `Applied ${daysAgo(d)}` : "";

  const node = el("article", { class: "card", draggable: "true", "data-id": job.id, tabindex: "0",
    onclick: () => openJob(job.id), onkeydown: (e) => e.key === "Enter" && openJob(job.id) },
    el("div", { class: "title", text: job.title }),
    job.company ? el("div", { class: "company", text: job.company + (job.location ? ` · ${job.location}` : "") }) : null,
    chips.length ? el("div", { class: "chips" }, chips) : null,
    meta ? el("div", { class: "meta", text: meta }) : null);
  node.addEventListener("dragstart", (e) => { e.dataTransfer.setData("text/plain", job.id); node.classList.add("dragging"); });
  node.addEventListener("dragend", () => node.classList.remove("dragging"));
  return node;
}

const daysAgo = (d) => (d === null ? "" : d === 0 ? "today" : d === 1 ? "yesterday" : `${d} days ago`);

function render() {
  const board = $("board");
  board.replaceChildren(...STAGES.map((stage) => {
    const jobs = state.jobs.filter((j) => j.status === stage).sort((a, b) => (b.updatedOn || "").localeCompare(a.updatedOn || ""));
    const col = el("section", { class: "column", "data-stage": stage },
      el("h3", {}, el("span", {}, el("i", { class: "dot", style: `background: var(${STAGE_COLOR[stage]})` }), stage), el("span", { class: "count", text: String(jobs.length) })),
      jobs.length ? jobs.map(card) : el("div", { class: "hint", text: stage === "Saved" ? "Jobs you want to apply to" : "Drag a job here" }));
    col.addEventListener("dragover", (e) => { e.preventDefault(); col.classList.add("over"); });
    col.addEventListener("dragleave", () => col.classList.remove("over"));
    col.addEventListener("drop", (e) => { e.preventDefault(); col.classList.remove("over"); moveJob(e.dataTransfer.getData("text/plain"), stage); });
    return col;
  }));
  const empty = state.jobs.length === 0;
  $("empty").hidden = !empty;
  board.hidden = empty;
  $("stats").hidden = empty;
  renderStats();
}

function moveJob(id, stage) {
  const job = state.jobs.find((j) => j.id === id);
  if (!job || job.status === stage) return;
  job.status = stage;
  job.statusChangedOn = today();
  job.updatedOn = new Date().toISOString();
  if (stage === "Applied" && !job.appliedOn) job.appliedOn = today();
  save();
  render();
  toast(`Moved "${job.title}" to ${stage}`);
}

// ---------- the analysis panel ----------
function renderAnalysis(a) {
  const panel = $("analysis-panel");
  if (!a) {
    panel.replaceChildren(el("p", { class: "muted" }, "Paste the posting and press ", el("b", { text: "Analyze" }), ". The ML.NET model reads the title and text and fills in what it finds."));
    return;
  }
  const parts = [];
  if (a.family) {
    parts.push(el("div", { class: "facet" },
      el("h4", { text: "Job family (ML.NET)" }),
      el("div", { class: "big", text: a.family.name }),
      el("div", { class: "bar" }, el("i", { style: `width: ${Math.round(a.family.confidence * 100)}%` })),
      el("div", { class: "alt" }, el("span", { text: `${pct(a.family.confidence)} sure` }),
        el("span", { text: a.family.alternatives.slice(1).map((x) => `${x.name} ${pct(x.confidence)}`).join(" · ") }))));
  }
  if (a.occupation) {
    const prep = a.occupation.preparation;
    parts.push(el("div", { class: "facet" },
      el("h4", { text: "Closest official occupation (O*NET)" }),
      el("a", { href: a.occupation.url, target: "_blank", rel: "noopener", class: "big", text: `${a.occupation.title} ↗` }),
      el("p", { class: "muted", text: "Open it for typical pay, job outlook and what the work involves." }),
      prep ? el("p", {}, el("b", { text: prep.name.replace(/^Job Zone [^:]+: /, "") }), ". ", prep.education) : null));
  }
  const facts = [
    ["Pay", a.salary ? a.salary.text + (a.salary.period !== "year" && a.salary.annualMin ? ` (≈ ${money(a.salary.annualMin)}${a.salary.annualMax !== a.salary.annualMin ? "–" + money(a.salary.annualMax) : ""} a year)` : "") : "Not stated"],
    ["Work mode", a.workMode || "Not stated"],
    ["Job type", a.employmentType || "Not stated"],
    ["Experience", a.yearsExperience !== null && a.yearsExperience !== undefined ? `${a.yearsExperience}+ years` : "Not stated"],
    ["Seniority", a.seniority || "Not stated"],
  ];
  parts.push(el("div", { class: "facts" }, facts.map(([k, v]) => el("div", { class: "fact" }, el("span", { text: k }), el("b", { text: v })))));
  if (a.skills.length) {
    const have = new Set(a.match?.matched || []);
    parts.push(el("div", { class: "facet" },
      el("h4", { text: a.match ? "Skills asked for (green = on your resume)" : "Skills asked for" }),
      el("div", { class: "chips" }, a.skills.map((s) => el("span", { class: a.match ? (have.has(s) ? "chip good" : "chip miss") : "chip", text: s })))));
  }
  if (a.match) {
    parts.push(el("div", { class: "facet" },
      el("h4", { text: "Resume match" }),
      el("div", { class: "match-score", text: pct(a.match.score) }),
      el("p", { class: "muted", text: a.match.missing.length ? `Missing: ${a.match.missing.join(", ")}` : "Your resume covers every skill it asks for." })));
  } else if (a.skills.length && !state.resume) {
    parts.push(el("p", { class: "muted" }, "Add ", el("b", { text: "My resume" }), " to see how well you match."));
  }
  panel.replaceChildren(...parts);
}

// ---------- the job dialog ----------
let editing = null;
let pendingAnalysis = null;

function openJob(id) {
  const form = $("job-form");
  form.reset();
  editing = id ? state.jobs.find((j) => j.id === id) : null;
  pendingAnalysis = editing?.analysis || null;
  $("job-dialog-title").textContent = editing ? "Edit job" : "Add a job";
  $("delete-btn").hidden = !editing;
  const job = editing || { status: "Saved" };
  for (const name of ["title", "company", "status", "appliedOn", "location", "salaryText", "url", "posting", "notes"]) form.elements[name].value = job[name] || "";
  renderAnalysis(pendingAnalysis);
  $("job-dialog").showModal();
}

$("analyze-btn").addEventListener("click", async () => {
  const form = $("job-form");
  const title = form.elements.title.value.trim();
  const posting = form.elements.posting.value.trim();
  if (!title && !posting) return toast("Add a job title or paste the posting first.");
  const btn = $("analyze-btn");
  btn.disabled = true;
  btn.textContent = "Analyzing…";
  try {
    pendingAnalysis = await analyze(title, posting);
    renderAnalysis(pendingAnalysis);
    if (pendingAnalysis.salary && !form.elements.salaryText.value) form.elements.salaryText.value = pendingAnalysis.salary.text;
    if (pendingAnalysis.workMode === "Remote" && !form.elements.location.value) form.elements.location.value = "Remote";
  } catch (err) {
    toast("Couldn't reach the analyzer. Is the server running?");
    console.error(err);
  } finally {
    btn.disabled = false;
    btn.textContent = "✨ Analyze with ML.NET";
  }
});

$("job-form").addEventListener("submit", (e) => {
  const f = e.target.elements;
  const now = new Date().toISOString();
  const values = Object.fromEntries(["title", "company", "status", "appliedOn", "location", "salaryText", "url", "posting", "notes"].map((n) => [n, f[n].value.trim()]));
  if (values.status !== "Saved" && !values.appliedOn) values.appliedOn = today();
  if (editing) {
    if (editing.status !== values.status) values.statusChangedOn = today();
    Object.assign(editing, values, { analysis: pendingAnalysis, updatedOn: now });
  } else {
    state.jobs.push({ id: newId(), ...values, analysis: pendingAnalysis, createdOn: today(), statusChangedOn: today(), updatedOn: now });
  }
  save();
  render();
  toast(editing ? "Job updated" : "Job added");
});

$("delete-btn").addEventListener("click", () => {
  if (!editing) return;
  state.jobs = state.jobs.filter((j) => j.id !== editing.id);
  save();
  render();
  $("job-dialog").close();
  toast("Job deleted");
});

// ---------- resume ----------
$("resume-btn").addEventListener("click", () => {
  $("resume-form").elements.resume.value = state.resume || "";
  $("resume-dialog").showModal();
});

$("resume-form").addEventListener("submit", async (e) => {
  state.resume = e.target.elements.resume.value.trim();
  save();
  const jobs = state.jobs.filter((j) => j.title || j.posting);
  toast(jobs.length ? `Updating resume matches for ${jobs.length} jobs…` : "Resume saved");
  for (const j of jobs) {
    try { j.analysis = await analyze(j.title, j.posting); } catch { /* keep the old analysis */ }
  }
  save();
  render();
  if (jobs.length) toast("Resume matches updated");
});

// ---------- export, import and examples ----------
$("export-btn").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify(state, null, 2)], { type: "application/json" });
  const a = el("a", { href: URL.createObjectURL(blob), download: `jobpilot-${today()}.json` });
  a.click();
  URL.revokeObjectURL(a.href);
});

$("import-file").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  try {
    const data = JSON.parse(await file.text());
    if (!Array.isArray(data.jobs)) throw new Error("no jobs");
    state.jobs = data.jobs;
    state.resume = data.resume || state.resume;
    save();
    render();
    toast(`Imported ${data.jobs.length} jobs`);
  } catch {
    toast("That file isn't a JobPilot export.");
  }
  e.target.value = "";
});

const EXAMPLES = [
  { title: "Registered Nurse - Medical/Surgical", company: "Riverside Hospital", location: "Chicago, IL", status: "Applied", ago: 9,
    posting: "Provide direct patient care on a 30-bed med/surg unit. Assess patients, give medications and document in Epic. Active RN license and BLS certification required; 12-hour night shifts. $42-$55/hour. Full-time." },
  { title: "Senior Software Engineer", company: "Northwind Labs", location: "Remote", status: "Interview", ago: 15,
    posting: "Design and build backend services in C# and .NET on Azure. You'll own APIs end to end and mentor junior developers. 5+ years of experience with SQL Server, Docker and Kubernetes. Remote. $150,000 - $180,000 per year." },
  { title: "CDL-A Truck Driver", company: "Lakeshore Freight", location: "Milwaukee, WI", status: "Saved", ago: 1,
    posting: "Drive regional routes and deliver freight to distribution centers, home most weekends. Class A CDL and a clean driving record required. $0.65 per mile, sign-on bonus. Full-time." },
];

$("examples-btn").addEventListener("click", async () => {
  const btn = $("examples-btn");
  btn.disabled = true;
  btn.textContent = "Analyzing 3 postings…";
  for (const x of EXAMPLES) {
    const date = localDate(new Date(Date.now() - x.ago * 86400000));
    const job = { id: newId(), title: x.title, company: x.company, location: x.location, status: x.status, posting: x.posting, url: "", notes: "",
      appliedOn: x.status === "Saved" ? "" : date, createdOn: date, statusChangedOn: date, updatedOn: new Date().toISOString(), analysis: null, salaryText: "" };
    try {
      job.analysis = await analyze(job.title, job.posting);
      job.salaryText = job.analysis.salary?.text || "";
    } catch { /* still add the job */ }
    state.jobs.push(job);
  }
  save();
  render();
  btn.disabled = false;
  btn.textContent = "Try 3 example jobs";
});

for (const btn of document.querySelectorAll("[data-close]")) btn.addEventListener("click", () => btn.closest("dialog").close());
$("add-btn").addEventListener("click", () => openJob(null));
$("empty-add").addEventListener("click", () => openJob(null));

render();
