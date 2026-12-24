"use strict";
const { questions, dots, gram, majors } = window.DATA;
const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
};

let ratings = questions.map(() => 1);
let selected = null;

// Same maths as recommend.py: a rating of 1 adds nothing, 5 adds the full question vector.
const weights = () => ratings.map((r) => (r - 1) / 4);

function scores() {
  const w = weights();
  let squared = 0;
  w.forEach((a, i) => w.forEach((b, j) => { squared += a * b * gram[i][j]; }));
  const norm = Math.sqrt(squared);
  return majors.map((_, m) =>
    norm ? w.reduce((sum, a, q) => sum + a * dots[q][m], 0) / norm : 0);
}

function visible() {
  const degree = $("degree").value;
  return majors.map((_, i) => i).filter((i) => !degree || majors[i].name.endsWith(degree));
}

function ranked(all) {
  return visible().filter((i) => all[i] > 0).sort((a, b) => all[b] - all[a]).slice(0, 10);
}

function renderRanking(all, top) {
  const list = $("ranking");
  list.replaceChildren();
  if (!top.length) {
    list.append(el("li", { className: "hint", textContent: "Move a slider above 1 to see matches." }));
    return;
  }
  const best = all[top[0]];
  top.forEach((i) => {
    const bar = el("span", { className: "bar" });
    bar.style.width = `${(all[i] / best) * 100}%`;
    const button = el("button", { type: "button", onclick: () => select(i) },
      el("span", { textContent: majors[i].name }),
      el("span", { className: "value", textContent: all[i].toFixed(3) }),
      el("span", { className: "track" }, bar));
    button.setAttribute("aria-pressed", i === selected);
    list.append(el("li", {}, button));
  });
}

const SVG = "http://www.w3.org/2000/svg";
const circles = majors.map((major, i) => {
  const c = document.createElementNS(SVG, "circle");
  c.setAttribute("cx", 20 + major.x * 560);
  c.setAttribute("cy", 20 + major.y * 360);
  c.setAttribute("r", 7);
  c.addEventListener("click", () => select(i));
  c.addEventListener("pointermove", (event) => {
    const tip = $("tooltip");
    const box = tip.parentElement.getBoundingClientRect();
    tip.textContent = `${major.name}: ${scores()[i].toFixed(3)}`;
    tip.hidden = false;
    tip.style.left = `${Math.min(event.clientX - box.left + 10, box.width - tip.offsetWidth - 8)}px`;
    tip.style.top = `${event.clientY - box.top + 12}px`;
  });
  c.addEventListener("pointerleave", () => { $("tooltip").hidden = true; });
  $("map").append(c);
  return c;
});

function renderMap(top) {
  const shown = new Set(visible());
  circles.forEach((c, i) => {
    c.style.display = shown.has(i) ? "" : "none";
    c.classList.toggle("top", top.includes(i));
    c.classList.toggle("selected", i === selected);
  });
}

function renderDetail(all) {
  const panel = $("detail");
  panel.replaceChildren();
  if (selected === null) {
    panel.append(el("h2", { textContent: "Why this major?" }),
      el("p", { className: "hint", textContent: "Pick a major in the list or on the map." }));
    return;
  }
  const major = majors[selected];
  const w = weights();
  const parts = questions.map((q, i) => [q, w[i] * dots[i][selected]])
    .filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]);
  const total = parts.reduce((sum, [, v]) => sum + v, 0);

  panel.append(el("h2", { textContent: major.name }),
    el("p", { className: "hint", textContent: `Fit score ${all[selected].toFixed(3)}` }));
  panel.append(el("h3", { textContent: "Where the score comes from" }));
  panel.append(parts.length
    ? el("ul", {}, ...parts.slice(0, 3).map(([q, v]) =>
        el("li", { textContent: `${q}: ${Math.round((v / total) * 100)}%` })))
    : el("p", { className: "hint", textContent: "None of your rated interests appear in these courses." }));

  panel.append(el("h3", { textContent: "Words that stand out in its courses" }),
    el("div", { className: "chips" }, ...major.words.map((t) => el("span", { textContent: t }))));
  panel.append(el("h3", { textContent: "Most similar majors" }),
    el("div", { className: "chips" }, ...major.near.map(([j]) =>
      el("button", { type: "button", textContent: majors[j].name, onclick: () => select(j) }))));

  const list = el("ul", { className: "courses" });
  const fill = (query) => list.replaceChildren(...major.courses
    .filter((t) => t.toLowerCase().includes(query.toLowerCase()))
    .map((t) => el("li", { textContent: t })));
  const search = el("input", { type: "search", id: "course-search", placeholder: "Filter courses",
    ariaLabel: "Filter courses", oninput: (e) => fill(e.target.value) });
  fill("");
  panel.append(el("h3", { textContent: `Courses (${major.courses.length})` }), search, list);
}

function render() {
  const all = scores();
  const top = ranked(all);
  renderRanking(all, top);
  renderMap(top);
  renderDetail(all);
  try { localStorage.setItem("ratings", JSON.stringify(ratings)); } catch { /* storage blocked */ }
}

function select(i) {
  selected = i;
  render();
}

function buildSliders() {
  $("sliders").replaceChildren(...questions.map((question, i) => {
    const output = el("output", { textContent: ratings[i] });
    const input = el("input", { type: "range", id: `q${i}`, min: 1, max: 5, step: 1, value: ratings[i] });
    input.addEventListener("input", () => {
      ratings[i] = Number(input.value);
      output.textContent = input.value;
      render();
    });
    return el("div", { className: "question" },
      el("label", { htmlFor: `q${i}` }, el("span", { textContent: question }), output), input);
  }));
}

try {
  const saved = JSON.parse(localStorage.getItem("ratings"));
  if (Array.isArray(saved) && saved.length === questions.length &&
      saved.every((r) => Number.isInteger(r) && r >= 1 && r <= 5)) ratings = saved;
} catch { /* first visit or storage blocked */ }

$("degree").addEventListener("change", render);
$("reset").addEventListener("click", () => {
  ratings = questions.map(() => 1);
  selected = null;
  buildSliders();
  render();
});
buildSliders();
render();
