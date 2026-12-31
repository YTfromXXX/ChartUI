import test from "node:test";
import assert from "node:assert";
import { readFileSync } from "node:fs";
import * as m from "../console_model.js";
import { PLAY, TAXONOMY, DIRECTORY, KIT, LOUNGE, STAGE, BACKSTORY } from "../demo_data.js";

const clone = (o) => JSON.parse(JSON.stringify(o));

test("themes keep the body aqua and give the side menu only the chosen gem", () => {
  const red = m.theme("gemRed"), blue = m.theme("gemBlue");
  assert.strictEqual(red["--side-base"], "#D7263D"); assert.strictEqual(blue["--side-base"], "#2E6BE6");
  for (const k of ["--bg", "--panel", "--ink", "--line"]) assert.strictEqual(red[k], blue[k]);
  for (const bad of ["gemPink", "", "__proto__", "toString", null, 5]) assert.throws(() => m.theme(bad), /unknown_gem/);
});

test("title call fills the single {~} slot with safe plain text", () => {
  assert.strictEqual(m.renderTitleCall("知識旅行 — {~}", "医者と批評家"), "知識旅行 — 医者と批評家");
  for (const bad of ["", "   ", "x".repeat(41), "<b>", "a&b", 'q"q', "it's", "{~}", "a{b", "line\nbreak", null, 5]) assert.throws(() => m.renderTitleCall("t {~}", bad), /bad_title/, String(bad));
  for (const t of ["no slot", "{~} and {~}", null]) assert.throws(() => m.renderTitleCall(t, "ok"), /template_needs_exactly_one_slot/);
});

test("the shipped play is valid, fictional and hands over to the next channel", () => {
  assert.ok(m.validatePlay(PLAY));
  assert.strictEqual(PLAY.channel, 14); assert.strictEqual(PLAY.scenes.at(-1).next.channel, 15);
  assert.strictEqual(PLAY.setting.sideMenuGem, "gemRed"); assert.strictEqual(PLAY.setting.palette, "aqua");
  const who = Object.entries(PLAY.characters);
  assert.deepStrictEqual(who.map(([, c]) => c.gem).sort(), [null, "gemBlue", "gemGreen", "gemRed"].sort());
  assert.ok(who.every(([, c]) => c.fictional === true));
  assert.strictEqual(who.filter(([, c]) => c.sideMenu).length, 1); assert.strictEqual(PLAY.characters.sorrel.gem, "gemRed");
});

test("real people's names cannot enter a character or a line", () => {
  for (const name of ["ヴェサリウス", "Vesalius", "カルカール", "John Hunter", "ハンター", "Tiziano", "Burke"]) {
    const a = clone(PLAY); a.characters.sorrel.name = name; assert.throws(() => m.validatePlay(a), /real_person_name_in_character/, name);
    const b = clone(PLAY); b.scenes[1].lines[0].text = "これは " + name + " の話"; assert.throws(() => m.validatePlay(b), /real_person_name_in_line/, name);
  }
  const c = clone(PLAY); c.characters.calla.fictional = false; assert.throws(() => m.validatePlay(c), /character_must_be_fictional/);
});

test("other play violations are refused with fixed reasons", () => {
  const cases = [
    [(p) => { p.format = "x"; }, /not_a_provisional_play/], [(p) => { p.isProvisional = false; }, /not_a_provisional_play/], [(p) => { p.channel = 20; }, /bad_channel/],
    [(p) => { p.scenes[0].lines[0].who = "nobody"; }, /bad_line/], [(p) => { p.scenes[0].lines[0].text = "x".repeat(61); }, /bad_line/], [(p) => { p.scenes[0].lines[0].text = "<b>x</b>"; }, /markup_in_line/],
    [(p) => { p.scenes[1].id = "s1"; }, /scene_ids/], [(p) => { p.scenes.at(-1).next.channel = 14; }, /bad_next_channel/], [(p) => { delete p.scenes.at(-1).next; }, /last_scene/],
    [(p) => { p.setting.sideMenuGem = "gemBlue"; }, /side_menu_fairy_must_match/], [(p) => { p.characters.moll.sideMenu = true; }, /side_menu_fairy_must_match/], [(p) => { p.characters.calla.gem = "gemPink"; }, /unknown_gem/],
    [(p) => { p.title.template = "no slot"; }, /title_template/], [(p) => { p.note = "A true history."; }, /note_must_say_it_is_fiction/], [(p) => { p.scenes = []; }, /scene_count/],
  ];
  for (const [edit, re] of cases) { const p = clone(PLAY); edit(p); assert.throws(() => m.validatePlay(p), re); }
});

test("the cursor walks the scenes, substitutes the title, and reports the hand-over once", () => {
  const c = new m.PlayCursor(PLAY);
  assert.strictEqual(c.channel, 14); assert.ok(c.lines()[0].text.includes("医者と批評家"));
  assert.ok(c.lines("星の旅")[0].text.includes("星の旅") && !c.lines("星の旅")[0].text.includes("{~}"));
  assert.throws(() => c.lines("<x>"), /bad_title/);
  let n = 0; while (c.next().moved) n += 1;
  assert.strictEqual(n, PLAY.scenes.length - 1); assert.ok(c.done); assert.strictEqual(c.channel, 15);
  assert.strictEqual(c.prev(), false);
  assert.deepStrictEqual(c.next().handover, { channel: 15, note: PLAY.scenes.at(-1).next.note });
  const d = new m.PlayCursor(PLAY); assert.strictEqual(d.prev(), false); assert.strictEqual(d.channel, 14);
});

test("fairy shapes are plain vector data in the gem colour, with optional umbrella and water", () => {
  const plain = m.fairyShapes({ gem: "gemBlue" }), full = m.fairyShapes({ gem: "gemBlue", umbrella: true, underwater: true });
  assert.ok(full.length > plain.length); assert.ok(plain.some((s) => s.a.fill === "#2E6BE6"));
  const text = JSON.stringify(full);
  for (const bad of ["script", "href", "onload", "url(", "http"]) assert.ok(!text.includes(bad), bad);
  assert.ok(full.every((s) => ["ellipse", "circle", "path", "line"].includes(s.tag)));
  assert.throws(() => m.fairyShapes({ gem: "x" }), /unknown_gem/);
});

test("rows for the tables come from the data and show owner-named models as unverified", () => {
  const rows = m.taxonomyRows(TAXONOMY);
  assert.strictEqual(rows.length, 8); assert.deepStrictEqual(rows.find((r) => r.id === "E3").named, ["nano-b3 (unverified)"]); assert.ok(rows.find((r) => r.id === "E1").leaves === "none");
  assert.ok(rows.find((r) => r.id === "E8").planOnly === true);
  const dir = m.directoryRows(DIRECTORY);
  assert.ok(dir.some((d) => d.local === "cloud-vultr-server-ops" && d.nurses.length === 3) && dir.every((d) => !JSON.stringify(d).includes("@")));
});

test("model and page have no network, storage, eval or markup injection", () => {
  const src = ["../console_model.js", "../console.js"].map((f) => readFileSync(new URL(f, import.meta.url), "utf8")).join("\n").split("\n").filter((l) => !/^\s*(\/\/|\/\*)/.test(l)).join("\n");
  for (const bad of ["fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "sessionStorage", "document.cookie", "innerHTML", "outerHTML", "insertAdjacentHTML", "eval(", "new Function", "document.write", "import("]) assert.ok(!src.includes(bad), bad);
  const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");
  assert.ok(html.includes("default-src 'none'") && html.includes("script-src 'self'") && !/<script(?![^>]*\bsrc=)/.test(html) && !/\son[a-z]+=/.test(html));
});

test("the floor plan places every department in exactly one wing and cannot drift", () => {
  const rows = m.wardRows(DIRECTORY);
  assert.deepStrictEqual(rows.map((r) => r.id), ["reception", "library", "observation", "serverhall", "corridor"]);
  assert.deepStrictEqual(rows.flatMap((r) => r.departments).sort(), DIRECTORY.entries.map((e) => e.local).filter((x, i, a) => a.indexOf(x) === i).sort());
  assert.deepStrictEqual(rows.find((r) => r.id === "observation").departments, ["care-derma-guide", "care-psych-guide"]);
  assert.deepStrictEqual(rows.find((r) => r.id === "corridor").departments, []);
  const missing = clone(DIRECTORY); missing.entries.push({ local: "new-dept-x", charge: [], nurses: [] });
  assert.throws(() => m.wardRows(missing), /department_not_in_plan/);
  const gone = clone(DIRECTORY); gone.entries = gone.entries.filter((e) => e.local !== "study-labs-forms");
  assert.throws(() => m.wardRows(gone), /plan_names_unknown_department/);
});

test("the gemRed kit is provisional, unintegrated, unverified and has a safe title slot", () => {
  assert.ok(m.validateKit(KIT));
  const rows = m.kitRows(KIT);
  assert.deepStrictEqual(rows.map((r) => r.kind), ["gospel", "revelation", "paper", "play"]);
  assert.strictEqual(rows.find((r) => r.kind === "play").label, "王オイディプス");
  assert.ok(rows.every((r) => r.status === "unverified")); assert.strictEqual(KIT.owner, "sorrel"); assert.strictEqual(PLAY.characters.sorrel.gem, KIT.gem);
  const cases = [(k) => { k.source.status = "connected"; }, (k) => { k.belongings[0].verified = true; }, (k) => { k.belongings[3].template = "no slot"; }, (k) => { k.belongings[0].label = "<b>x</b>"; },
    (k) => { k.belongings[1].id = "gospel"; }, (k) => { k.gospelsReference.verified = true; }, (k) => { k.gospelsReference.rows[0].people = Array(13).fill("x"); }, (k) => { k.isProvisional = false; }];
  for (const edit of cases) { const k = clone(KIT); edit(k); assert.throws(() => m.validateKit(k)); }
});

test("the lounge story is fiction, design-only, fills the title slot safely and ends by stopping", () => {
  assert.ok(m.validateLounge(LOUNGE));
  const sc = m.loungeScenes(LOUNGE, "ネオ風");
  assert.ok(sc[2].lines[0].startsWith("ネオ風は")); assert.ok(m.loungeScenes(LOUNGE)[2].lines[0].startsWith("Bは"));
  assert.throws(() => m.loungeScenes(LOUNGE, "<b>"), /bad_title/);
  const cards = m.loungeCards(LOUNGE); assert.deepStrictEqual(cards.map((c) => c.label), ["ラウンジA(コインロッカーIDM)", "ラウンジB"]);
  assert.strictEqual(LOUNGE.scenes.at(-1).lounge, "*"); assert.strictEqual(LOUNGE.wellbeing.stopLabel, "休む");
  const cases = [(l) => { l.musicApi.status = "connected"; }, (l) => { l.travel.status = "connected"; }, (l) => { l.travel.links = [{ url: "https://x.example" }]; }, (l) => { l.affiliate.label = "ad"; },
    (l) => { l.heroine.adult = false; }, (l) => { l.narrator.fictional = false; }, (l) => { l.scenes[0].lines[0].text = "Lounge Neo へようこそ"; }, (l) => { l.scenes[1].lines[0].text = "今すぐ来ないと損です"; },
    (l) => { l.scenes[1].lines[0].text = "<b>x</b>"; }, (l) => { l.scenes[1].lines[0].who = "aster"; }, (l) => { l.scenes.at(-1).lounge = "A"; }, (l) => { l.tasks.ledger_check.local_only = false; },
    (l) => { l.lounges[0].tasks = ["nope"]; }, (l) => { l.musicApi.rules = ["ok"]; }, (l) => { l.wellbeing.stopLabel = ""; }, (l) => { l.lounges[0].music.bpmRange = [140, 90]; }];
  for (const edit of cases) { const l = clone(LOUNGE); edit(l); assert.throws(() => m.validateLounge(l)); }
});

test("the paper stage is fiction, four acts in order, claims unchecked, and backdrops are plain deterministic shapes", () => {
  assert.ok(m.validatePaperStage(STAGE));
  const acts = m.stageActs(STAGE);
  assert.deepStrictEqual(acts.map((a) => a.id), ["ki", "sho", "ten", "ketsu"]);
  assert.deepStrictEqual(acts.map((a) => a.backdrop), ["canal_morning", "workshop_court", "archive_hall", "card_table"]);
  assert.ok(acts.every((a) => a.claims.every((c) => c.status === "unchecked")));
  const speakers = new Set(acts.flatMap((a) => a.lines.map((l) => l.who))); assert.deepStrictEqual([...speakers].sort(), ["blue", "guest", "luna6", "red"]);
  for (const id of Object.keys(STAGE.backdrops)) {
    const a = m.backdropShapes(STAGE, id), b = m.backdropShapes(STAGE, id);
    assert.deepStrictEqual(a, b); assert.ok(a.length > 5 && a.every((s) => ["rect", "circle", "ellipse", "path", "line"].includes(s.tag)));
    const text = JSON.stringify(a); for (const bad of ["script", "href", "http", "url(", "onload"]) assert.ok(!text.includes(bad), bad);
  }
  for (const bad of ["__proto__", "toString", "nope", ""]) assert.throws(() => m.backdropShapes(STAGE, bad), /unknown_backdrop/);
  const cases = [(p) => { p.characters.luna6.fictional = false; }, (p) => { p.characters.guest.name = "ウォーホル"; }, (p) => { p.acts[0].lines[0].text = "ポケモンの話"; }, (p) => { p.acts[1].lines[0].who = "warhol"; },
    (p) => { p.claims.c_cards_venice.status = "verified"; }, (p) => { p.acts[0].backdrop = "nope"; }, (p) => { p.acts[0].claims = ["nope"]; }, (p) => { p.transition.durationMs = 5000; }, (p) => { p.transition.reducedMotion = "fade"; },
    (p) => { p.acts.reverse(); }, (p) => { p.music.status = "connected"; }, (p) => { p.music.candidates[0].verified = true; }, (p) => { p.voice.stop = ""; }, (p) => { p.acts[3].lines.at(-1).who = "red"; },
    (p) => { p.acts[0].lines[0].text = "<b>x</b>"; }, (p) => { p.note = "A true history."; }, (p) => { p.characters.red.gem = "gemBlue"; }, (p) => { p.backdrops.canal_morning.kind = "photo"; }];
  for (const edit of cases) { const p = clone(STAGE); edit(p); assert.throws(() => m.validatePaperStage(p)); }
});

test("the choice scene is neutral: three equal options, nothing pre-selected, no pressure wording, a rest option", () => {
  assert.ok(m.validateChoice(STAGE));
  const v = m.choiceView(STAGE); assert.deepStrictEqual(v.options.map((o) => o.label), ["LOVE STORY", "MYSTERY", "休む"]); assert.strictEqual(v.afterAct, "ten");
  assert.deepStrictEqual(m.toneFor(STAGE, "love"), { rest: false, tone: "love" }); assert.deepStrictEqual(m.toneFor(STAGE, "rest"), { rest: true, tone: null }); assert.throws(() => m.toneFor(STAGE, "x"), /unknown_option/);
  const cases = [(p) => { p.choice.preselected = "love"; }, (p) => { p.choice.urgency = true; }, (p) => { p.choice.stored = true; }, (p) => { p.choice.equalWeight = false; }, (p) => { p.choice.options.pop(); },
    (p) => { p.choice.options[2].id = "other"; }, (p) => { p.choice.options[0].effect = "今すぐ選ばないと後悔します"; }, (p) => { p.choice.prompt = "残りわずか。みんなが選んでいます"; }, (p) => { p.choice.afterAct = "nope"; }, (p) => { p.choice.options[1].label = "LOVE STORY"; }];
  for (const edit of cases) { const p = clone(STAGE); edit(p); assert.throws(() => m.validateChoice(p)); }
});

test("comments are in-memory plain text with no links, addresses or markup, capped per act", () => {
  const b = new m.CommentBoard(STAGE);
  assert.strictEqual(b.add("ten", "書庫の場面は、もう少し静かに。"), 1); assert.deepStrictEqual(b.list("ten"), ["書庫の場面は、もう少し静かに。"]); assert.deepStrictEqual(b.list("ki"), []);
  for (const bad of ["", "   ", "x".repeat(201), "<b>x</b>", "see https://x.example", "www.x.example", "name at-sign: \u0040", "line\nbreak", null, 5]) assert.throws(() => b.add("ten", bad), /bad_comment/, String(bad));
  assert.throws(() => b.add("nope", "ok"), /unknown_act/); assert.throws(() => b.list("__proto__"), /unknown_act/);
  for (let i = 1; i < STAGE.comments.maxPerAct; i++) b.add("ten", "m" + i);
  assert.throws(() => b.add("ten", "one more"), /comment_limit/);
});

test("the backstory sheets are fictional adults tied to the stage, and the borrowed-voice slots stay empty", () => {
  assert.ok(m.validateBackstory(BACKSTORY, STAGE));
  assert.deepStrictEqual(Object.keys(BACKSTORY.sheets), ["red", "blue"]); assert.strictEqual(BACKSTORY.voiceSlots.slots.every((x) => x.phrase === null), true);
  const cases = [(b) => { b.sheets.red.adult = false; }, (b) => { b.sheets.red.gem = "gemBlue"; }, (b) => { b.voiceSlots.slots[0].phrase = "copied words"; }, (b) => { b.voiceSlots.verified = true; }, (b) => { b.sheets.blue.timeline[0].text = "ウォーホルの話"; },
    (b) => { b.sheets.blue.timeline = b.sheets.blue.timeline.slice(0, 2); }, (b) => { b.sheets.blue.linkedActs = ["nope"]; }, (b) => { b.sheets.red.limits = []; }, (b) => { b.note = "A true story."; }, (b) => { b.sheets.red.timeline[0].text = "<b>"; }];
  for (const edit of cases) { const b = clone(BACKSTORY); edit(b); assert.throws(() => m.validateBackstory(b, STAGE)); }
});
