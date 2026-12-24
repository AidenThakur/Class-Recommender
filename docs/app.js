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
const SHORT = ["Software", "Math and data", "Machines", "Living things", "Outdoors and wildlife",
  "Physical sciences", "Health and fitness", "Mind and behavior", "Teaching", "History and culture",
  "Politics and law", "Business", "Writing and media", "Art and performance", "Languages"];
const SVG = "http://www.w3.org/2000/svg";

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

const ranked = (all) =>
  visible().filter((i) => all[i] > 0).sort((a, b) => all[b] - all[a]).slice(0, 10);

const svg = (tag, attrs, text) => {
  const node = document.createElementNS(SVG, tag);
  Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, v));
  if (text) node.textContent = text;
  return node;
};

// Where each interest sits: the weighted centre of the five majors that match it best.
const regions = dots.map((row, q) => {
  const best = row.map((v, i) => [v, i]).sort((a, b) => b[0] - a[0]).slice(0, 5);
  const total = best.reduce((s, [v]) => s + v, 0);
  const mean = (key) => best.reduce((s, [v, i]) => s + v * majors[i][key], 0) / total;
  return { label: SHORT[q], x: mean("x"), y: mean("y") };
});

let size = { w: 800, h: 500 };
const place = (p) => [30 + p.x * (size.w - 60), 24 + p.y * (size.h - 48)];
const boxes = [];
const overlaps = (b) => boxes.some((o) =>
  b.x < o.x + o.w && o.x < b.x + b.w && b.y < o.y + o.h && o.y < b.y + b.h);

// Add a label at the first candidate position that fits inside the plot and hits nothing.
function label(text, className, candidates) {
  const node = svg("text", { class: className }, text);
  $("map").append(node);
  for (const [x, y, anchor] of candidates) {
    node.setAttribute("x", x);
    node.setAttribute("y", y);
    if (anchor) node.style.textAnchor = anchor;
    const b = node.getBBox();
    const box = { x: b.x, y: b.y, w: b.width, h: b.height };
    if (b.x >= 2 && b.x + b.width <= size.w - 2 && b.y >= 2 && b.y + b.height <= size.h - 2 && !overlaps(box)) {
      boxes.push(box);
      return;
    }
  }
  node.remove();
}

const circles = majors.map((major, i) => {
  const c = svg("circle", { tabindex: 0, role: "button", "aria-label": major.name });
  c.addEventListener("click", () => select(i));
  c.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(i); }
  });
  c.addEventListener("pointermove", (event) => {
    const tip = $("tooltip");
    const box = $("plot").getBoundingClientRect();
    tip.textContent = `${major.name}: ${scores()[i].toFixed(3)}`;
    tip.hidden = false;
    tip.style.left = `${Math.max(4, Math.min(event.clientX - box.left + 10, box.width - tip.offsetWidth - 4))}px`;
    tip.style.top = `${event.clientY - box.top + 14}px`;
  });
  c.addEventListener("pointerleave", () => { $("tooltip").hidden = true; });
  return c;
});

function renderMap(all, top) {
  const map = $("map");
  size = { w: map.clientWidth, h: map.clientHeight };
  map.setAttribute("viewBox", `0 0 ${size.w} ${size.h}`);
  map.replaceChildren();
  boxes.length = 0;
  const shown = visible();
  const best = top.length ? all[top[0]] : 0;
  const base = size.w < 500 ? 3 : 4.5;
  // Weakest first so that strong matches are drawn on top.
  [...shown].sort((a, b) => all[a] - all[b]).forEach((i) => {
    const strength = best ? (all[i] / best) ** 2 : 0;
    const [x, y] = place(majors[i]);
    const c = circles[i];
    c.setAttribute("cx", x);
    c.setAttribute("cy", y);
    c.setAttribute("r", base + strength * base * 1.4);
    c.style.fill = `color-mix(in oklab, var(--hot) ${Math.round(strength * 100)}%, var(--dot))`;
    c.classList.toggle("selected", i === selected);
    map.append(c);
  });
  const named = [...new Set([...(selected !== null && shown.includes(selected) ? [selected] : []), ...top.slice(0, 5)])];
  named.forEach((i) => {
    const [x, y] = place(majors[i]);
    const short = majors[i].name.replace(/ Concentration/, "");
    label(short.length > 38 ? `${short.slice(0, 36)}…` : short, "name",
      [[x + 14, y + 4, "start"], [x - 14, y + 4, "end"], [x, y - 15, "middle"], [x, y + 23, "middle"],
       [x + 10, y - 16, "start"], [x - 10, y + 26, "end"]]);
  });
  regions.forEach((r) => {
    const [x, y] = place(r);
    label(r.label, "region", [[x, y - 14], [x, y + 22], [x, y - 30]]);
  });
}

function renderRanking(all, top) {
  const list = $("ranking");
  list.replaceChildren();
  if (!top.length) {
    list.append(el("li", { className: "quiet", textContent: "Move any slider to see matches." }));
    return;
  }
  top.forEach((i) => {
    const button = el("button", { type: "button", onclick: () => select(i) },
      el("span", { textContent: majors[i].name }),
      el("span", { className: "num", textContent: all[i].toFixed(3) }));
    button.setAttribute("aria-pressed", i === selected);
    list.append(el("li", {}, button));
  });
}

function renderDetail(all) {
  const panel = $("detail");
  panel.replaceChildren();
  if (selected === null) {
    panel.append(el("p", { className: "quiet", textContent: "Click a dot or a match to see why it fits, what it covers and what is near it." }));
    return;
  }
  const major = majors[selected];
  const w = weights();
  const parts = SHORT.map((q, i) => [q, w[i] * dots[i][selected]])
    .filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]);
  const total = parts.reduce((sum, [, v]) => sum + v, 0);
  const why = parts.length
    ? `Score ${all[selected].toFixed(3)}, mostly from ${parts.slice(0, 3)
        .map(([q, v]) => `${q.toLowerCase()} (${Math.round((v / total) * 100)}%)`).join(", ")}.`
    : "None of your rated interests appear in its courses.";
  const near = el("p", {}, "Similar: ");
  major.near.slice(0, 3).forEach(([j], n) => near.append(n ? "; " : "",
    el("button", { type: "button", className: "link", textContent: majors[j].name, onclick: () => select(j) })));
  panel.append(el("h2", { textContent: major.name }),
    el("p", { textContent: why }),
    el("p", { textContent: `Common course words: ${major.words.slice(0, 6).join(", ")}.` }),
    near,
    el("details", {}, el("summary", { textContent: `${major.courses.length} courses` }),
      el("ul", { className: "courses" }, ...major.courses.map((t) => el("li", { textContent: t })))));
}

function render() {
  const all = scores();
  const top = ranked(all);
  renderMap(all, top);
  renderRanking(all, top);
  renderDetail(all);
  try { localStorage.setItem("ratings", JSON.stringify(ratings)); } catch { /* storage blocked */ }
}

function select(i) {
  selected = i;
  render();
}

function buildSliders() {
  $("sliders").replaceChildren(...questions.map((question, i) => {
    const input = el("input", { type: "range", id: `q${i}`, min: 1, max: 5, step: 1, value: ratings[i] });
    input.addEventListener("input", () => { ratings[i] = Number(input.value); render(); });
    return el("label", { className: "question", title: question }, SHORT[i], input);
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
new ResizeObserver(render).observe($("plot"));
