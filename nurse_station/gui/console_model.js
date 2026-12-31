// Pure model of the nurse-station console: themes, title call, play validation and cursor, fairy shapes. No DOM, no network, no storage.
export const GEMS = {
  gemRed: { base: "#D7263D", light: "#FF7A8A", dark: "#8F1224" },
  gemBlue: { base: "#2E6BE6", light: "#8FB4FF", dark: "#173F94" },
  gemGreen: { base: "#1FA76B", light: "#7DE0B2", dark: "#0F6B43" },
};
export const AQUA = { bg: "#E6FAFF", panel: "#CFF3FA", ink: "#0B3A47", line: "#7CCBDB" };
export const BANNED_REAL_NAMES = ["vesalius", "ヴェサリウス", "calcar", "カルカール", "hunter", "ハンター", "titian", "tiziano", "ティツィアーノ", "テツィアーノ", "byrne", "burke", "hare", "ヘア", "バーク", "brodie", "knox", "stevenson", "スティーブンソン"];
export const TITLE_SLOT = "{~}";
export const MAX_TITLE = 40;
export const MAX_LINE = 60;

/** Colours for the whole console: the body stays aqua, only the side menu takes the chosen gem. */
export function theme(sideMenuGem) {
  if (!Object.prototype.hasOwnProperty.call(GEMS, sideMenuGem)) throw new Error("unknown_gem");
  const g = GEMS[sideMenuGem];
  return { "--bg": AQUA.bg, "--panel": AQUA.panel, "--ink": AQUA.ink, "--line": AQUA.line, "--side-base": g.base, "--side-light": g.light, "--side-dark": g.dark };
}

/** Fill the {~} slot of a title call. The result is plain text: the caller must set it with textContent. */
export function renderTitleCall(template, title) {
  if (typeof template !== "string" || template.split(TITLE_SLOT).length !== 2) throw new Error("template_needs_exactly_one_slot");
  if (typeof title !== "string" || title.trim().length < 1 || title.length > MAX_TITLE || /[<>&"'\u0000-\u001f]/.test(title) || title.includes("{") || title.includes("}")) throw new Error("bad_title");
  return template.replace(TITLE_SLOT, title.trim());
}

const hasBanned = (s) => BANNED_REAL_NAMES.some((n) => String(s).toLowerCase().includes(n.toLowerCase()));

/** Validate a fairy-play/1 document. Throws a fixed reason. Characters must be fictional and must not carry the name of a real person. */
export function validatePlay(play) {
  if (!play || play.format !== "fairy-play/1" || play.isProvisional !== true) throw new Error("not_a_provisional_play");
  const ids = Object.keys(play.characters || {});
  if (ids.length < 2 || ids.length > 8) throw new Error("character_count");
  for (const id of ids) {
    const c = play.characters[id];
    if (c.fictional !== true) throw new Error("character_must_be_fictional");
    if (c.gem !== null && !Object.prototype.hasOwnProperty.call(GEMS, c.gem)) throw new Error("unknown_gem");
    if (hasBanned(id) || hasBanned(c.name) || hasBanned(c.role)) throw new Error("real_person_name_in_character");
  }
  if (typeof play.title.template !== "string" || play.title.template.split(TITLE_SLOT).length !== 2) throw new Error("title_template");
  renderTitleCall(play.title.template, play.title.default);
  if (!Object.prototype.hasOwnProperty.call(GEMS, play.setting.sideMenuGem)) throw new Error("unknown_gem");
  if (!Number.isInteger(play.channel) || play.channel < 1 || play.channel > 19) throw new Error("bad_channel");
  const seen = new Set();
  let sideMenuOwners = ids.filter((i) => play.characters[i].sideMenu).length;
  if (sideMenuOwners !== 1 || play.characters[ids.find((i) => play.characters[i].sideMenu)].gem !== play.setting.sideMenuGem) throw new Error("side_menu_fairy_must_match_the_setting");
  if (!Array.isArray(play.scenes) || play.scenes.length < 1 || play.scenes.length > 30) throw new Error("scene_count");
  for (const s of play.scenes) {
    if (typeof s.id !== "string" || seen.has(s.id)) throw new Error("scene_ids");
    seen.add(s.id);
    if (!Array.isArray(s.lines) || s.lines.length < 1 || s.lines.length > 8) throw new Error("line_count");
    for (const l of s.lines) {
      if (!ids.includes(l.who) || typeof l.text !== "string" || l.text.length < 1 || l.text.length > MAX_LINE) throw new Error("bad_line");
      if (hasBanned(l.text)) throw new Error("real_person_name_in_line");
      if (/[<>]/.test(l.text)) throw new Error("markup_in_line");
    }
    if (s.next !== undefined && (!Number.isInteger(s.next.channel) || s.next.channel < 1 || s.next.channel > 19 || s.next.channel === play.channel)) throw new Error("bad_next_channel");
  }
  if (!play.scenes[play.scenes.length - 1].next) throw new Error("the_last_scene_must_hand_over_to_the_next_channel");
  if (!/not (a )?historical record|no .*historical record|nothing in the play is a historical record/i.test(play.note)) throw new Error("note_must_say_it_is_fiction");
  return true;
}

/** Steps through the scenes. It never loops and never jumps channels by itself: the hand-over is reported when the last scene is passed. */
export class PlayCursor {
  constructor(play) { validatePlay(play); this.play = play; this.i = 0; this.channel = play.channel; this.done = false; }
  get scene() { return this.play.scenes[this.i]; }
  lines(title) {
    const t = title === undefined ? this.play.title.default : title;
    return this.scene.lines.map((l) => ({ who: l.who, name: this.play.characters[l.who].name, gem: this.play.characters[l.who].gem, text: l.text.split(TITLE_SLOT).join(renderTitleCall(TITLE_SLOT, t)) }));
  }
  next() {
    if (this.i < this.play.scenes.length - 1) { this.i += 1; return { moved: true, handover: null }; }
    this.done = true;
    const h = this.scene.next;
    this.channel = h.channel;
    return { moved: false, handover: { channel: h.channel, note: h.note || "" } };
  }
  prev() { if (this.i > 0 && !this.done) { this.i -= 1; return true; } return false; }
}

/** Shapes (not markup) of a modest, abstract fairy silhouette in a gem colour, optionally holding an umbrella and standing in water. */
export function fairyShapes({ gem, umbrella = false, underwater = false }) {
  if (!Object.prototype.hasOwnProperty.call(GEMS, gem)) throw new Error("unknown_gem");
  const g = GEMS[gem];
  const s = [
    { tag: "ellipse", a: { cx: 60, cy: 100, rx: 34, ry: 62, transform: "rotate(-24 60 100)", fill: g.light, "fill-opacity": "0.5", stroke: g.base, "stroke-width": "2" } },
    { tag: "ellipse", a: { cx: 160, cy: 100, rx: 34, ry: 62, transform: "rotate(24 160 100)", fill: g.light, "fill-opacity": "0.5", stroke: g.base, "stroke-width": "2" } },
    { tag: "circle", a: { cx: 110, cy: 60, r: 24, fill: "#F3D9C6" } },
    { tag: "path", a: { d: "M 86 56 q 24 -34 48 0 q -6 -8 -24 -10 q -18 2 -24 10 z", fill: g.dark } },
    { tag: "path", a: { d: "M 92 86 L 128 86 L 110 200 Z", fill: g.base, stroke: g.dark, "stroke-width": "2" } },
    { tag: "line", a: { x1: 96, y1: 100, x2: 72, y2: 140, stroke: "#F3D9C6", "stroke-width": "6", "stroke-linecap": "round" } },
    { tag: "line", a: { x1: 124, y1: 100, x2: 148, y2: 140, stroke: "#F3D9C6", "stroke-width": "6", "stroke-linecap": "round" } },
    { tag: "line", a: { x1: 104, y1: 200, x2: 102, y2: 240, stroke: "#F3D9C6", "stroke-width": "5", "stroke-linecap": "round" } },
    { tag: "line", a: { x1: 116, y1: 200, x2: 118, y2: 240, stroke: "#F3D9C6", "stroke-width": "5", "stroke-linecap": "round" } },
    { tag: "circle", a: { cx: 102, cy: 61, r: 3, fill: "#2b2b2b" } },
    { tag: "circle", a: { cx: 118, cy: 61, r: 3, fill: "#2b2b2b" } },
  ];
  if (umbrella) {
    s.push({ tag: "path", a: { d: "M 30 20 q 80 -60 160 0 z", fill: g.base, stroke: g.dark, "stroke-width": "2" } });
    s.push({ tag: "line", a: { x1: 110, y1: 20, x2: 110, y2: 86, stroke: g.dark, "stroke-width": "3" } });
  }
  if (underwater) {
    for (const [cx, cy, r] of [[40, 200, 5], [70, 230, 3], [180, 210, 6], [150, 245, 4], [30, 120, 3]]) s.push({ tag: "circle", a: { cx, cy, r, fill: "none", stroke: AQUA.line, "stroke-width": "2" } });
  }
  return s;
}

export function taxonomyRows(t) {
  return Object.entries(t.classes).map(([id, c]) => ({ id, label: c.label, tier: c.tier, access: c.access, leaves: c.dataLeaves, key: c.keyPolicy, consent: c.consentRequired, planOnly: c.planOnly,
    named: t.userNamed.filter((u) => u.class === id).map((u) => u.name + " (unverified)") }));
}

export function directoryRows(dir) {
  const seen = new Set();
  return dir.entries.filter((e) => (seen.has(e.local) ? false : seen.add(e.local))).map((e) => ({ local: e.local, charge: e.charge || [], nurses: (e.nurses || []).map((n) => ({ id: n.id, role: n.role, gem: n.gem })) }));
}

/** Wings of the SF hospital: which room each department sits in. Every department is in exactly one wing; the corridor holds no department. */
export const WARDS = [
  { id: "reception", label: "受付 Reception", look: "white-and-cyan", note: "mail gateway (content-blind)", locals: ["cloud-flare-nurse-station", "cloud-hot_info-access"] },
  { id: "library", label: "書庫 Library", look: "brass-and-green-lamp", note: "forms, ledger, provenance", locals: ["study-labs-forms"] },
  { id: "observation", label: "観察室 Observation", look: "hologram-and-scrubs", note: "general information only; nothing stored", locals: ["care-derma-guide", "care-psych-guide"] },
  { id: "serverhall", label: "サーバー室 Server hall", look: "racks-and-cyan-glass", note: "plans only; a human runs every step", locals: ["cloud-vultr-server-ops", "cloud-apollo-graph-server"] },
  { id: "corridor", label: "時計の廊下 Corridor", look: "hourglass-and-amber", note: "status and time; no department", locals: [] },
];

/** Rows for the floor plan. Throws if a department is missing from the plan or placed twice, so the plan can never drift from the directory. */
export function wardRows(dir) {
  const locals = directoryRows(dir).map((d) => d.local);
  const placed = WARDS.flatMap((w) => w.locals);
  if (new Set(placed).size !== placed.length) throw new Error("department_placed_twice");
  for (const l of locals) if (!placed.includes(l)) throw new Error("department_not_in_plan");
  for (const l of placed) if (!locals.includes(l)) throw new Error("plan_names_unknown_department");
  return WARDS.map((w) => ({ id: w.id, label: w.label, look: w.look, note: w.note, departments: [...w.locals] }));
}

/** Validate gem-kit/1: provisional, nothing integrated, nothing verified by default, no long quotation, a single {~} slot in the play template. */
export function validateKit(kit) {
  if (!kit || kit.format !== "gem-kit/1" || kit.isProvisional !== true || !Object.prototype.hasOwnProperty.call(GEMS, kit.gem)) throw new Error("not_a_provisional_kit");
  if (kit.source.status !== "not_integrated") throw new Error("source_must_not_be_integrated");
  if (!Array.isArray(kit.belongings) || kit.belongings.length < 1 || kit.belongings.length > 12) throw new Error("belongings_count");
  const ids = new Set();
  for (const b of kit.belongings) {
    if (typeof b.id !== "string" || ids.has(b.id)) throw new Error("belonging_ids");
    ids.add(b.id);
    if (b.verified !== false) throw new Error("belongings_start_unverified");
    if (typeof b.label !== "string" || b.label.length < 1 || b.label.length > 40 || /[<>]/.test(b.label)) throw new Error("bad_label");
    if (typeof b.note !== "string" || b.note.length > 400) throw new Error("bad_note");
    if (b.kind === "play") { renderTitleCall(b.template, b.default); }
  }
  for (const r of kit.gospelsReference.rows) {
    if (r.people.length > 12 || r.places.length > 12 || [...r.people, ...r.places].some((x) => x.length > 20 || /[<>]/.test(x))) throw new Error("reference_row_too_long");
  }
  if (kit.gospelsReference.verified !== false) throw new Error("reference_must_be_unverified");
  return true;
}

export function kitRows(kit) {
  validateKit(kit);
  return kit.belongings.map((b) => ({ id: b.id, kind: b.kind, label: b.kind === "play" ? renderTitleCall(b.template, b.default) : b.label, status: "unverified" }));
}

const LOUNGE_BANNED = ["lounge neo", "zuenos", "mild seven", "nutaku", "セックス", "エロ", "全裸"];

/** Validate lounge-trip/1: fiction, design-only music and travel slots, an always-visible stop, no streak or urgency wording, no real venue names. */
export function validateLounge(l) {
  if (!l || l.format !== "lounge-trip/1" || l.isProvisional !== true) throw new Error("not_a_provisional_lounge");
  if (l.narrator.fictional !== true || l.heroine.fictional !== true || l.heroine.adult !== true) throw new Error("characters_must_be_fictional_adults");
  if (l.musicApi.status !== "not_integrated" || l.travel.status !== "not_integrated" || l.affiliate.status !== "not_integrated") throw new Error("slots_must_not_be_integrated");
  if (l.travel.links.length !== 0) throw new Error("no_links_until_the_owner_supplies_them");
  if (!l.musicApi.rules.some((r) => r.includes("never stored")) || !l.travel.rules.some((r) => r.includes("PR"))) throw new Error("missing_safety_rules");
  if (l.affiliate.label !== "PR" || !l.wellbeing.stopLabel) throw new Error("disclosure_and_stop_required");
  renderTitleCall(l.titleSlot.template, l.titleSlot.default);
  const ids = new Set(l.lounges.map((x) => x.id));
  for (const [id, t] of Object.entries(l.tasks)) { if (t.local_only !== true || (t.lounge !== "*" && !ids.has(t.lounge))) throw new Error("bad_task"); }
  for (const x of l.lounges) { for (const t of x.tasks) if (!l.tasks[t]) throw new Error("unknown_task"); if (x.music.bpmRange[0] >= x.music.bpmRange[1]) throw new Error("bad_bpm"); }
  const seen = new Set();
  for (const sc of l.scenes) {
    if (seen.has(sc.id) || (sc.lounge !== "*" && !ids.has(sc.lounge))) throw new Error("bad_scene");
    seen.add(sc.id);
    for (const line of sc.lines) { if (line.who !== l.narrator.id || line.text.length < 1 || line.text.length > 60 || /[<>]/.test(line.text)) throw new Error("bad_line"); }
  }
  const blob = JSON.stringify(l).toLowerCase();
  for (const b of LOUNGE_BANNED) { if (blob.includes(b.toLowerCase())) throw new Error("banned_word"); }
  for (const w of ["連続", "ストリーク", "残りわずか", "今すぐ", "見逃", "limited time", "streak"]) { if (JSON.stringify(l.scenes).includes(w) || JSON.stringify(l.tasks).includes(w)) throw new Error("urgency_wording"); }
  if (l.scenes.at(-1).lounge !== "*") throw new Error("the_story_must_end_by_stopping");
  return true;
}

/** Scenes with the {~} slot filled by a safe title. Text is plain; the caller sets it with textContent. */
export function loungeScenes(l, title) {
  validateLounge(l);
  const t = title === undefined ? l.titleSlot.default : title;
  const fill = (s) => s.split("{~}").join(renderTitleCall("{~}", t));
  return l.scenes.map((sc) => ({ id: sc.id, lounge: sc.lounge, lines: sc.lines.map((x) => fill(x.text)) }));
}

export function loungeCards(l, title) {
  validateLounge(l);
  const t = title === undefined ? l.titleSlot.default : title;
  return l.lounges.map((x) => ({ id: x.id, label: x.label.split("{~}").join(renderTitleCall("{~}", t)), mood: x.mood, genre: x.music.genre, bpm: x.music.bpmRange.join("-"), tasks: x.tasks.map((k) => ({ id: k, label: l.tasks[k].label })) }));
}
