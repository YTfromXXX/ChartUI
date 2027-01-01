import { PLAY, TAXONOMY, DIRECTORY, KIT, LOUNGE, STAGE, BACKSTORY } from "./demo_data.js";
import { GEMS, theme, renderTitleCall, PlayCursor, fairyShapes, taxonomyRows, directoryRows, wardRows, kitRows, loungeScenes, loungeCards, validateLounge, stageActs, backdropShapes, choiceView, toneFor, CommentBoard, validateBackstory } from "./console_model.js";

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

function renderHeader() { const t = renderTitleCall(PLAY.title.template, title); $("titleCall").textContent = t; $("sideTitle").textContent = t; }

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

let psAct = 0, psRested = false, psTone = "";
const board = new CommentBoard(STAGE);
validateBackstory(BACKSTORY, STAGE);
function renderExtras(actId) {
  const cv = choiceView(STAGE);
  const box = $("choiceBox"); box.hidden = psRested || actId !== cv.afterAct;
  $("choicePrompt").textContent = cv.prompt;
  const btns = $("choiceBtns"); btns.replaceChildren();
  for (const o of cv.options) { const b = el("button", { type: "button", title: o.effect }, []); b.textContent = o.label + " — " + o.effect; b.addEventListener("click", () => { const t = toneFor(STAGE, o.id); if (t.rest) { psRested = true; } psTone = t.rest ? "" : "語り口: " + o.label; renderStage2(); }); btns.appendChild(b); }
  $("choiceTone").textContent = psTone;
  const ul = $("cmList"); ul.replaceChildren();
  for (const t of board.list(actId)) ul.appendChild(el("li", { text: t }));
}
const bio = $("bio");
for (const [id, s] of Object.entries(BACKSTORY.sheets)) bio.appendChild(el("div", { class: "room", "data-sheet": id }, [el("h3", { text: s.name + " (" + s.gem + ")" }), el("ul", {}, s.timeline.map((t) => el("li", { text: t.text }))), el("p", { class: "note", text: "望み: " + s.wants.join(" / ") })]));
bio.appendChild(el("div", { class: "room" }, [el("h3", { text: "語りの借用枠" }), el("p", { class: "note", text: "MothBlast: 未確認・空欄(あなたが読んだ短い文を、出典つきで入れてください)" })]));
$("cmAdd").addEventListener("click", () => { try { board.add(STAGE.acts[psAct].id, $("cmIn").value); $("cmIn").value = ""; $("cmErr").textContent = ""; renderStage2(); } catch { $("cmErr").textContent = "1〜200文字。< > @ とリンクは使えません。"; } });
function renderStage2() {
  const acts = stageActs(STAGE);
  $("psTitle").textContent = STAGE.working_title;
  const a = acts[psAct];
  const back = $("psBack"); back.replaceChildren();
  for (const sh of backdropShapes(STAGE, a.backdrop)) { const n = document.createElementNS(SVGNS, sh.tag); for (const [k, v] of Object.entries(sh.a)) n.setAttribute(k, String(v)); back.appendChild(n); }
  back.setAttribute("data-backdrop", a.backdrop);
  $("psAct").textContent = a.label + " (" + (psAct + 1) + " / " + acts.length + ")";
  const box = $("psLines"); box.replaceChildren();
  if (psRested) box.appendChild(el("p", { class: "line", text: "おやすみなさい。続きは、またいつでも。" }));
  else for (const l of a.lines) box.appendChild(el("p", { class: "line", "data-gem": String(l.gem) }, [el("b", { text: l.name + "：" }), el("span", { text: l.text })]));
  renderExtras(a.id);
  $("psClaims").textContent = "要確認の主張(未確認): " + a.claims.map((c) => c.id).join(", ");
}
$("psNext").addEventListener("click", () => { psTone = ""; if (!psRested && psAct < STAGE.acts.length - 1) psAct += 1; renderStage2(); });
$("psPrev").addEventListener("click", () => { if (!psRested && psAct > 0) psAct -= 1; renderStage2(); });
$("psRest").addEventListener("click", () => { psRested = true; renderStage2(); });
renderStage2();
let lTitle = LOUNGE.titleSlot.default, lIdx = 0, rested = false;
function renderLounge() {
  validateLounge(LOUNGE);
  const scenes = loungeScenes(LOUNGE, lTitle);
  $("lunaFairy").replaceChildren(fairy({ gem: "gemBlue", underwater: true }, "Luna-6, aqua spin"));
  const cards = $("cards"); cards.replaceChildren();
  for (const k of loungeCards(LOUNGE, lTitle)) cards.appendChild(el("div", { class: "room", "data-lounge": k.id }, [el("h3", { text: k.label }), el("p", { class: "note", text: k.mood }), el("p", { class: "note", text: k.genre + " / BPM " + k.bpm + " (仮)" })]));
  $("narr").textContent = rested ? "おやすみなさい。続きは、またいつでも。" : scenes[lIdx].lines.join(" ");
  for (const room of cards.children) room.classList.toggle("active", !rested && (scenes[lIdx].lounge === "*" || room.getAttribute("data-lounge") === scenes[lIdx].lounge));
  const ul = $("tasks"); ul.replaceChildren();
  for (const [id, t] of Object.entries(LOUNGE.tasks)) {
    const box = el("input", { type: "checkbox", id: "task-" + id }); const lab = el("label", { for: "task-" + id, text: " " + t.label + " (この画面の中だけ)" });
    ul.appendChild(el("li", {}, [box, lab]));
  }
  $("prbox").textContent = LOUNGE.affiliate.label + ": " + LOUNGE.affiliate.disclosure + " (リンクは未設定)";
  $("slots").textContent = "音楽API: 未接続(メタデータのみ・鍵は保存しない) / 旅行・提携: 未接続(Trip.com は名前のみ・未確認)";
}
$("lnext").addEventListener("click", () => { if (!rested && lIdx < LOUNGE.scenes.length - 1) lIdx += 1; renderLounge(); });
$("lprev").addEventListener("click", () => { if (!rested && lIdx > 0) lIdx -= 1; renderLounge(); });
$("rest").addEventListener("click", () => { rested = true; renderLounge(); });
$("loungeIn").addEventListener("input", (e) => { try { loungeScenes(LOUNGE, e.target.value); lTitle = e.target.value; $("loungeErr").textContent = ""; renderLounge(); } catch { $("loungeErr").textContent = "1〜40文字。< > & 引用符は使えません。"; } });
renderLounge();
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
