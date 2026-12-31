import { PLAY, TAXONOMY, DIRECTORY, KIT } from "./demo_data.js";
import { GEMS, theme, renderTitleCall, PlayCursor, fairyShapes, taxonomyRows, directoryRows, wardRows, kitRows } from "./console_model.js";

const SVGNS = "http://www.w3.org/2000/svg";
const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, kids = []) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(props)) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); } kids.forEach((c) => e.appendChild(c)); return e; };

function fairy(opts, label) {
  const svg = document.createElementNS(SVGNS, "svg");
  svg.setAttribute("viewBox", "0 0 220 260"); svg.setAttribute("role", "img"); svg.setAttribute("aria-label", label);
  for (const sh of fairyShapes(opts)) { const n = document.createElementNS(SVGNS, sh.tag); for (const [k, v] of Object.entries(sh.a)) n.setAttribute(k, String(v)); svg.appendChild(n); }
  return svg;
}

const cursor = new PlayCursor(PLAY);
let title = PLAY.title.default;
let sideGem = PLAY.setting.sideMenuGem;

function applyTheme() { const t = theme(sideGem); for (const [k, v] of Object.entries(t)) document.documentElement.style.setProperty(k, v); $("sideGem").textContent = sideGem; }

function renderHeader() { $("titleCall").textContent = renderTitleCall(PLAY.title.template, title); }

function renderSide() {
  const box = $("sideFairy"); box.replaceChildren(fairy({ gem: sideGem }, "side-menu fairy, " + sideGem));
  const list = $("depts"); list.replaceChildren();
  for (const d of directoryRows(DIRECTORY)) {
    const li = el("li", {}, [el("strong", { text: d.local }), el("span", { text: " " + d.nurses.map((n) => n.id + ":" + n.role).join(" ") })]);
    list.appendChild(li);
  }
}

function renderStage() {
  $("channelNo").textContent = String(cursor.channel);
  $("sceneNo").textContent = (cursor.i + 1) + " / " + PLAY.scenes.length;
  $("setting").textContent = cursor.scene.setting;
  const lines = $("lines"); lines.replaceChildren();
  for (const l of cursor.lines(title)) lines.appendChild(el("p", { class: "line", "data-gem": String(l.gem) }, [el("b", { text: l.name + "：" }), el("span", { text: l.text })]));
  const stage = $("stageFairy"); stage.replaceChildren(fairy({ gem: "gemBlue", umbrella: true, underwater: true }, "winged fairy with an umbrella under water, gemBlue"));
  $("handover").textContent = cursor.done ? "次のチャンネル " + cursor.channel + " へ(" + (cursor.scene.next.note || "") + ")" : "";
}

function renderTaxonomy() {
  const body = $("taxBody"); body.replaceChildren();
  for (const r of taxonomyRows(TAXONOMY)) body.appendChild(el("tr", {}, [r.id, r.label, r.tier, r.access, r.leaves, r.key, r.consent ? "yes" : "no", r.named.join(", ")].map((t) => el("td", { text: t }))));
}

function renderPlan() {
  const box = $("plan"); box.replaceChildren();
  for (const w of wardRows(DIRECTORY)) {
    box.appendChild(el("div", { class: "room", "data-room": w.id }, [el("h3", { text: w.label }), el("p", { class: "note", text: w.note }), el("ul", {}, w.departments.map((d) => el("li", { text: d })))]));
  }
}
$("skin").addEventListener("click", () => { const on = document.body.classList.toggle("sf"); $("skin").setAttribute("aria-pressed", String(on)); $("skin").textContent = "SF病院スキン: " + (on ? "ON" : "OFF"); });
for (const r of kitRows(KIT)) $("kit").appendChild(el("li", { "data-kind": r.kind }, [el("b", { text: r.label }), el("span", { text: " (" + r.kind + ", " + r.status + ")" })]));
renderPlan();
$("next").addEventListener("click", () => { cursor.next(); renderStage(); });
$("prev").addEventListener("click", () => { cursor.prev(); renderStage(); });
$("gemRed").addEventListener("click", () => { sideGem = "gemRed"; applyTheme(); renderSide(); });
$("gemBlue").addEventListener("click", () => { sideGem = "gemBlue"; applyTheme(); renderSide(); });
$("gemGreen").addEventListener("click", () => { sideGem = "gemGreen"; applyTheme(); renderSide(); });
$("titleIn").addEventListener("input", (e) => {
  try { renderTitleCall(PLAY.title.template, e.target.value); title = e.target.value; $("titleErr").textContent = ""; renderHeader(); renderStage(); } catch { $("titleErr").textContent = "1〜40文字。< > & 引用符は使えません。"; }
});
$("titleIn").value = title;
applyTheme(); renderHeader(); renderSide(); renderStage(); renderTaxonomy();
