// Builds play/bcrn_deck.pptx from play/bcrn_game.json: BCRN_File as an IN-GAME card and the werewolf-style game 'fight over opacity'.
// Native shapes and one native chart only. No photo, no market, no price to maintain. The scene is shown as four builds (each slide adds a line).
// Usage:  NODE_PATH=<dir with pptxgenjs> SKILL_DIR=<pptx skill dir> node deck/bcrn_deck.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const SKILL_DIR = process.env.SKILL_DIR || fs.readdirSync("/root/.claude/skills/synced").map(d => path.join("/root/.claude/skills/synced", d, "pptx")).find(d => fs.existsSync(path.join(d, "scripts/apply_theme.js")));
const { applyTheme } = require(path.join(SKILL_DIR, "scripts/apply_theme.js"));
const D = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "play", "bcrn_game.json"), "utf8"));

const THEME = { name: "BcrnGame", headFontFace: "Yu Gothic", bodyFontFace: "Yu Gothic",
  colors: { dk1: "1B1A2E", lt1: "FFFFFF", dk2: "7B2118", lt2: "F7EEE9", accent1: "C0392B", accent2: "2B5F8A", accent3: "3B6D3B", accent4: "D9A441", accent5: "6B4C9A", accent6: "8A6A4A", hlink: "2B5F8A", folHlink: "6B4C9A" } };
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "BCRN_File(ゲームの札)と、不透明度の奪い合い";
pres.author = "Sonnet Browser (fictional demo)";
const C = pres.SchemeColor, S = pres.ShapeType;
pres.defineSlideMaster({ title: "LIGHT", background: { color: C.background1 }, slideNumber: { x: 9.2, y: 5.25, w: 0.5, h: 0.3, fontSize: 10, color: C.text2 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9, h: 0.8, fontSize: 28, bold: true, color: C.text1, align: "left", valign: "middle", margin: 0 }, text: "" } }] });
pres.defineSlideMaster({ title: "DARK", background: { color: C.text1 }, slideNumber: { x: 9.2, y: 5.25, w: 0.5, h: 0.3, fontSize: 10, color: C.background2 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9, h: 0.8, fontSize: 28, bold: true, color: C.background1, align: "left", valign: "middle", margin: 0 }, text: "" } }] });
const T = (s, text, o) => s.addText(text, Object.assign({ isTextBox: true, margin: 0, fontFace: "Yu Gothic", color: C.text1, valign: "top" }, o));
const R = (s, type, o) => s.addShape(type, o);
const REST = "休んでもかまいません。";

// 1. title
let s = pres.addSlide({ masterName: "DARK" });
T(s, "BCRN_File と、不透明度の奪い合い", { x: 0.7, y: 1.4, w: 8.6, h: 1.0, fontSize: 36, bold: true, color: C.background1, objectName: "Title" });
T(s, "ゲームの中だけの札と、人狼風のゲームの、デモ(創作)", { x: 0.7, y: 2.6, w: 8.6, h: 0.6, fontSize: 20, color: C.background2, objectName: "Subtitle" });
T(s, "BCRN_File は、ゲームの中だけの札です。お金でも、暗号資産でもなく、売りません。", { x: 0.7, y: 4.4, w: 8.6, h: 0.6, fontSize: 14, color: C.background2, objectName: "Caption" });
R(s, S.ellipse, { x: 7.4, y: 3.2, w: 1.8, h: 1.8, fill: { color: C.accent2, transparency: 55 }, line: { color: C.accent4, width: 2 }, objectName: "Motif back" });
R(s, S.ellipse, { x: 7.9, y: 3.7, w: 1.2, h: 1.2, fill: { color: C.accent1, transparency: 25 }, objectName: "Motif front" });
s.addNotes("ゲームの中だけの札の資料です。現実のお金や暗号資産とは、つながりません。");

// 2. the lines drawn first
s = pres.addSlide({ masterName: "LIGHT" });
s.addText("先に、線を引いておきます", { placeholder: "title" });
T(s, "しないこと", { x: 0.5, y: 1.3, w: 4.3, h: 0.4, fontSize: 18, bold: true, color: C.accent1, objectName: "No head" });
T(s, D.declined_as_asked.map((t, i) => ({ text: ["市場に、1,400 円台から放出すること", "経営側の操作で、価格を保ち続けること", "市場のランキングに載せて、確認すること", "アプリの価格を、札の価格の軸にすること", "既存の暗号資産より安全、と主張すること"][i], options: { bullet: true, breakLine: i < 4 } })), { x: 0.5, y: 1.8, w: 4.4, h: 2.6, fontSize: 13, paraSpaceAfter: 6, objectName: "No list" });
T(s, "できること", { x: 5.2, y: 1.3, w: 4.3, h: 0.4, fontSize: 18, bold: true, color: C.accent3, objectName: "Yes head" });
T(s, [{ text: "ゲームの中だけの札と、ポイント", options: { bullet: true, breakLine: true } }, { text: "人狼風のゲームと、アルカナの9人", options: { bullet: true, breakLine: true } }, { text: "ゲーム内の目盛り(DAY と Section)", options: { bullet: true, breakLine: true } }, { text: "決まりが公開の、焼却の演出", options: { bullet: true } }], { x: 5.2, y: 1.8, w: 4.3, h: 2.2, fontSize: 13, paraSpaceAfter: 6, objectName: "Yes list" });
T(s, "価格を操作して保つ仕組みは、多くの国と地域で、不公正な取引として禁止・規制されています(一般の知識。詳細は、法律の専門家に)。ポイントは、お金ではなく、引き出せません。", { x: 0.5, y: 4.5, w: 9.0, h: 0.7, fontSize: 12, color: C.text2, objectName: "Reason" });
s.addNotes("ご依頼のうち、市場への放出、価格の維持、ランキングへの掲載は、お受けしていません。理由は、価格操作が禁じられていること、買った人に損をさせかねないこと、です。");

// 3. the game
s = pres.addSlide({ masterName: "LIGHT" });
s.addText("人狼風のゲーム「不透明度の奪い合い」", { placeholder: "title" });
const dens = [0, 40, 0, 80, 0, 0, 60, 0, 20];
dens.forEach((t, i) => { const x = 0.6 + (i % 3) * 1.25, y = 1.35 + Math.floor(i / 3) * 1.2;
  R(s, S.roundRect, { x: x, y: y, w: 1.1, h: 1.05, rectRadius: 0.08, fill: { color: C.background1 }, line: { color: C.text2, width: 1 }, objectName: "Card base " + (i + 1) });
  R(s, S.roundRect, { x: x, y: y, w: 1.1, h: 1.05, rectRadius: 0.08, fill: { color: C.accent2, transparency: t }, objectName: "Card " + (i + 1) });
  R(s, S.ellipse, { x: x + 0.38, y: y + 0.3, w: 0.34, h: 0.34, fill: { color: C.background1 }, objectName: "Card badge " + (i + 1) });
  T(s, String(i + 1), { x: x + 0.38, y: y + 0.3, w: 0.34, h: 0.34, fontSize: 14, bold: true, align: "center", valign: "middle", objectName: "Card number " + (i + 1) }); });
T(s, "濃さ(不透明度)100 が、ふつう。かぶせるほど、うすくなる。", { x: 0.6, y: 5.0, w: 3.7, h: 0.4, fontSize: 11, color: C.text2, objectName: "Density note" });
T(s, [{ text: "夜: 奪う側(2人)が、札を1枚選び、濃さを40さげる(上から、かぶせる)", options: { bullet: true, breakLine: true } }, { text: "昼: みんなで1枚ずつ、指紋(SHA-256)を、公開の一覧と見くらべる。合わない札は、すり替え。濃さ0の札は、確かめられない", options: { bullet: true, breakLine: true } }, { text: "投票: 話し合って、1人を決める", options: { bullet: true, breakLine: true } }, { text: "初回の確かめの順番を決める権利(「最初の配列の決まり」)を、両方が、ほしがる", options: { bullet: true, breakLine: true } }, { text: "守る側の勝ち: 9枚すべてが、濃さ60以上で、3日。奪う側の勝ち: 濃さ0の札が、3枚", options: { bullet: true } }], { x: 4.6, y: 1.35, w: 4.9, h: 3.9, fontSize: 12, paraSpaceAfter: 6, objectName: "Rules" });
s.addNotes("ゲームの骨組みです。札の濃さを下げることは、ゲームの中の演出で、現実の何かをいじることではありません。");

// 4. the nine Arcana personas + the Fool
s = pres.addSlide({ masterName: "LIGHT" });
s.addText("アルカナの9人と、愚者(あなた)", { placeholder: "title" });
const per = D.game.personas;
per.slice(1).forEach((p, i) => { const x = 0.5 + (i % 3) * 2.05, y = 1.2 + Math.floor(i / 3) * 1.33;
  R(s, S.roundRect, { x: x, y: y, w: 1.95, h: 1.25, rectRadius: 0.08, fill: { color: C.background2 }, objectName: "Persona card " + p.arcana });
  R(s, S.ellipse, { x: x + 0.1, y: y + 0.1, w: 0.36, h: 0.36, fill: { color: [C.accent1, C.accent2, C.accent3, C.accent5, C.accent6][i % 5] }, objectName: "Persona badge " + p.arcana });
  T(s, String(p.arcana), { x: x + 0.1, y: y + 0.1, w: 0.36, h: 0.36, fontSize: 13, bold: true, color: C.background1, align: "center", valign: "middle", objectName: "Persona number " + p.arcana });
  T(s, p.name, { x: x + 0.54, y: y + 0.07, w: 1.35, h: 0.26, fontSize: 13, bold: true, objectName: "Persona name " + p.arcana });
  T(s, p.title, { x: x + 0.54, y: y + 0.3, w: 1.35, h: 0.22, fontSize: 10, color: C.accent1, objectName: "Persona title " + p.arcana });
  T(s, p.power, { x: x + 0.1, y: y + 0.58, w: 1.78, h: 0.64, fontSize: 10, color: C.text2, objectName: "Persona power " + p.arcana }); });
R(s, S.roundRect, { x: 6.8, y: 1.25, w: 2.7, h: 3.8, rectRadius: 0.1, fill: { color: C.text1 }, objectName: "Fool card" });
T(s, "0  愚者", { x: 7.0, y: 1.45, w: 2.3, h: 0.5, fontSize: 20, bold: true, color: C.background1, objectName: "Fool name" });
T(s, per[0].title + ": " + per[0].power + "。", { x: 7.0, y: 2.1, w: 2.3, h: 1.5, fontSize: 13, color: C.background2, objectName: "Fool text" });
T(s, "9人の力は、この資料の創作です。", { x: 7.0, y: 4.2, w: 2.3, h: 0.6, fontSize: 11, color: C.background2, objectName: "Fool note" });
s.addNotes("アルカナの名前は使っていますが、力の内容は、この資料の創作で、占いの意味とは関係ありません。");

// 5. fingerprint
s = pres.addSlide({ masterName: "LIGHT" });
s.addText("札の指紋: SHA-350", { placeholder: "title" });
const hex = D.fingerprint.digest_hex;
R(s, S.roundRect, { x: 0.5, y: 1.3, w: 9.0, h: 1.2, rectRadius: 0.08, fill: { color: C.text1 }, objectName: "Digest panel" });
T(s, hex.slice(0, 44) + "\n" + hex.slice(44), { x: 0.7, y: 1.45, w: 8.6, h: 0.9, fontFace: "Courier New", fontSize: 15, color: C.background1, objectName: "Digest" });
T(s, [{ text: "入力: 「" + D.fingerprint.sample_input + "」→ 350ビット = 16進で88桁", options: { bullet: true, breakLine: true } }, { text: "理想では、衝突に 2^175 の手間(175ビット)。ただし、この名前は、この資料の中だけで、標準ではない", options: { bullet: true, breakLine: true } }, { text: "本物の安全のためには、SHA-256 か SHA3-256 を使う。ゲームの札の指紋は、遊びの演出", options: { bullet: true, breakLine: true } }, { text: "AWS の 0.03 秒のショットは、設定できない(ショットは回数)。この指紋は、AWS では走らせていない", options: { bullet: true } }], { x: 0.5, y: 2.8, w: 9.0, h: 2.4, fontSize: 13, paraSpaceAfter: 6, objectName: "Fingerprint notes" });
s.addNotes("350ビットの指紋の例です。標準ではなく、安全の主張もしていません。");

// 6. BCRN_File in the game
s = pres.addSlide({ masterName: "LIGHT" });
s.addText("BCRN_File(ゲームの中だけの札)", { placeholder: "title" });
const names = Object.keys(D.holdings_in_game);
names.forEach((n, i) => { const v = D.holdings_in_game[n], y = 1.4 + i * 0.75;
  T(s, n, { x: 0.5, y: y, w: 0.8, h: 0.5, fontSize: 18, bold: true, valign: "middle", objectName: "Holder " + n });
  R(s, S.roundRect, { x: 1.4, y: y + 0.05, w: v * 0.6, h: 0.4, rectRadius: 0.06, fill: { color: [C.accent1, C.accent2, C.accent3, C.accent5][i] }, objectName: "Holding bar " + n });
  T(s, v + " 枚", { x: 1.5 + v * 0.6, y: y, w: 1.0, h: 0.5, fontSize: 16, valign: "middle", objectName: "Holding count " + n }); });
T(s, [{ text: "藍は、紅より、ふたつ多く持っている(7 と 5)", options: { bullet: true, breakLine: true } }, { text: "札の値は、ゲームの中の「ポイント」。お金ではなく、引き出せず、ゲームの外では、交換できない", options: { bullet: true, breakLine: true } }, { text: "値の決まりは、フェアリーごとに、ちがってよい(個性)", options: { bullet: true } }], { x: 0.5, y: 4.4, w: 9.0, h: 1.0, fontSize: 12, paraSpaceAfter: 4, objectName: "Holding notes" });
s.addNotes("4人のフェアリーの持ち札の数の例です。ゲームの中の数字で、現実の市場とは、つながりません。");

// 7. candy meters (native chart)
s = pres.addSlide({ masterName: "LIGHT" });
s.addText("DAY と Section(ゲーム内の目盛り)", { placeholder: "title" });
s.addChart(pres.charts.BAR, [{ name: "DAY_CANDY(1日1回)", labels: D.candy.days.map(d => "日" + d), values: D.candy.DAY_CANDY }, { name: "Section_Candy(1日に複数回)", labels: D.candy.days.map(d => "日" + d), values: D.candy.SECTION_CANDY }],
  { x: 0.5, y: 1.2, w: 6.0, h: 3.9, barDir: "col", barGrouping: "clustered", chartColors: ["2B5F8A", "D9A441"], showLegend: true, legendPos: "b", legendFontSize: 11, legendColor: "1B1A2E", catAxisLabelFontSize: 11, catAxisLabelColor: "1B1A2E", valAxisLabelFontSize: 11, valAxisLabelColor: "1B1A2E", valGridLine: { color: "D9D9D9", size: 0.5 }, catGridLine: { style: "none" }, showValue: true, dataLabelFontSize: 10, dataLabelColor: "1B1A2E", dataLabelPosition: "outEnd", showTitle: false, objectName: "Candy chart" });
T(s, [{ text: "DEMO の数字(創作)", options: { bold: true, breakLine: true } }, { text: "どちらも、ゲームの中の「行動の回数」の目盛り。価格でも、売買の合図でもない", options: { breakLine: true } }, { text: "DAY: 1日に1回まで。Section: 1日に何回でも(まとめて)", options: {} }], { x: 6.8, y: 1.4, w: 2.7, h: 3.0, fontSize: 12, paraSpaceAfter: 6, objectName: "Candy note" });
s.addNotes("スキャルピングの名前は、ゲームの中の行動の回数の目盛りに置き換えました。価格や売買の合図ではありません。");

// 8. burn as a public fixed rule
s = pres.addSlide({ masterName: "LIGHT" });
s.addText("焼却: 公開の、固定のルール", { placeholder: "title" });
const rows = [["日", ...D.candy.days.map(d => String(d))], ["使ったポイント", ...D.burn.spent_points.map(String)], ["焼却(その100分の1)", ...D.burn.burned_points.map(String)]];
s.addTable(rows.map((r, ri) => r.map((c, ci) => ({ text: c, options: { bold: ri === 0 || ci === 0, color: ri === 0 ? C.background1 : C.text1, fill: { color: ri === 0 ? C.accent2 : (ri % 2 ? C.background2 : C.background1) }, fontFace: "Yu Gothic", fontSize: 12, align: ci === 0 ? "left" : "center" } }))), { x: 0.5, y: 1.4, w: 9.0, colW: [2.2, 0.97, 0.97, 0.97, 0.97, 0.97, 0.97, 0.97], rowH: 0.5, border: { type: "solid", color: C.background2, pt: 0.5 }, objectName: "Burn table" });
T(s, [{ text: "毎日、決まりどおりに、使ったポイントの100分の1が、ゲームから消える(ゲームの演出)", options: { bullet: true, breakLine: true } }, { text: "経営側が、その日に変えるものでは、ない。価格を保つための道具でも、ない", options: { bullet: true, breakLine: true } }, { text: "決まりは、はじめから、全員に見えている", options: { bullet: true } }], { x: 0.5, y: 3.4, w: 9.0, h: 1.6, fontSize: 13, paraSpaceAfter: 6, objectName: "Burn notes" });
s.addNotes("焼却は、公開の固定ルールの演出です。ご依頼にあった、経営側の操作で毎日変えて価格を保つ形は、お受けしていません。");

// 9-12. the scene as four builds
D.scene.forEach((_, k) => {
  s = pres.addSlide({ masterName: "DARK" });
  s.addText("場面: 量子座標の空間で(" + (k + 1) + " / 4)", { placeholder: "title" });
  D.scene.slice(0, k + 1).forEach((ln, i) => { const col = { "紅": C.accent1, "藍": C.accent2, "朱": C.accent5 }[ln.who]; const y = 1.3 + i * 0.95;
    R(s, S.roundRect, { x: 0.5, y: y, w: 1.0, h: 0.46, rectRadius: 0.2, fill: { color: col }, objectName: "Speaker " + (i + 1) });
    T(s, ln.who, { x: 0.5, y: y, w: 1.0, h: 0.46, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle", objectName: "Speaker name " + (i + 1) });
    T(s, ln.line, { x: 1.7, y: y, w: 7.8, h: 0.8, fontSize: 16, color: C.background1, objectName: "Line " + (i + 1) }); });
  T(s, REST, { x: 0.5, y: 5.0, w: 6.0, h: 0.3, fontSize: 11, color: C.background2, objectName: "Rest" });
  s.addNotes("PowerPointの動きの機能は、使っていません。1枚ごとに、セリフが1行ずつ増えます。『現実の市場』という言い方にして、市場の名前は外しました。");
});

// 13b. the SHA-356 container
s = pres.addSlide({ masterName: "LIGHT" });
s.addText("SHA-350 を、SHA-356 の入れ物に", { placeholder: "title" });
const fpw = 8.4 * 350 / 356, tagw = 8.4 - fpw;
R(s, S.rect, { x: 0.5, y: 1.35, w: fpw, h: 0.6, fill: { color: C.accent2 }, objectName: "Fingerprint part" });
R(s, S.rect, { x: 0.5 + fpw, y: 1.35, w: tagw, h: 0.6, fill: { color: C.accent1 }, objectName: "Tag part" });
T(s, "350 ビットの指紋", { x: 0.5, y: 1.35, w: fpw, h: 0.6, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle", objectName: "Fingerprint label" });
T(s, "印 6 ビット", { x: 0.5 + fpw - 0.3, y: 2.0, w: 1.4, h: 0.3, fontSize: 11, color: C.accent1, objectName: "Tag label" });
const chex = D.fingerprint.container.container_hex;
R(s, S.roundRect, { x: 0.5, y: 2.45, w: 9.0, h: 1.1, rectRadius: 0.08, fill: { color: C.text1 }, objectName: "Container panel" });
T(s, chex.slice(0, 45) + "\n" + chex.slice(45), { x: 0.7, y: 2.6, w: 8.6, h: 0.8, fontFace: "Courier New", fontSize: 14, color: C.background1, objectName: "Container hex" });
T(s, [{ text: "356 ビット = 16 進で、ちょうど 89 桁(350 ビットは 87.5 桁で、88 桁に切り上げていた)", options: { bullet: true, breakLine: true } }, { text: "下位 6 ビットは、指紋から計算する印。打ちまちがいを見つける(ランダムな変化の約 64 分の 1 を見逃す)。安全のためのものではない", options: { bullet: true, breakLine: true } }, { text: "この例では、356 回の 1 ビットの変化のうち " + D.fingerprint.container.single_bit_flips_caught + " 回を見つけた", options: { bullet: true } }], { x: 0.5, y: 3.75, w: 9.0, h: 1.5, fontSize: 12, paraSpaceAfter: 4, objectName: "Container notes" });
s.addNotes("350ビットの指紋を、356ビットの入れ物に入れる形です。下の6ビットは打ちまちがいを見つける印で、安全の仕組みではありません。");

// 13c. implementation and plan
s = pres.addSlide({ masterName: "LIGHT" });
s.addText("BCRN_File の実装と計画", { placeholder: "title" });
const prow = [["", "項目", "状態"], ...D.plan.map(x => [x.id, x.item_ja, x.status_ja])];
s.addTable(prow.map((r, ri) => r.map((c, ci) => ({ text: c, options: { bold: ri === 0 || ci === 0, color: ri === 0 ? C.background1 : C.text1, fill: { color: ri === 0 ? C.accent2 : (ri % 2 ? C.background2 : C.background1) }, fontFace: "Yu Gothic", fontSize: 11 } }))), { x: 0.5, y: 1.25, w: 9.0, colW: [0.6, 5.4, 3.0], rowH: 0.4, border: { type: "solid", color: C.background2, pt: 0.5 }, objectName: "Plan table" });
T(s, "実装は python_vm_api/bcrn_file.py と bcrn_rack.py、schema/bcrn_rack.graphql(新しい3ファイル)。既存で変えたのは、graphql_runtime.py の配線だけ。名前は、フォルダの流儀に合わせた。", { x: 0.5, y: 4.85, w: 8.6, h: 0.45, fontSize: 11, color: C.text2, objectName: "Implementation note" });
s.addNotes("実装は新しい3ファイルで、既存のファイルで変えたのは、GraphQLの配線だけです。あなたが書き換えたP3(gemFairy達に聞く)とP4(Swift環境)は、これからです。");

// 13. what to decide next
s = pres.addSlide({ masterName: "LIGHT" });
s.addText("次に決めること(あなたの決定)", { placeholder: "title" });
T(s, [{ text: "ゲームの決まり(夜と昼の細かい順、勝ち負け)を、どこまで詰めるか", options: { bullet: true, breakLine: true } }, { text: "アルカナ9人の力と口ぐせ", options: { bullet: true, breakLine: true } }, { text: "札の「ポイント」の決まり(ゲームの中だけ。お金にしない)", options: { bullet: true, breakLine: true } }, { text: "本物のトークンを出したい場合は、先に、法律の専門家に相談する(この資料の範囲の外)", options: { bullet: true, breakLine: true } }, { text: "GraphQL への追加(P3)をするか。型の自動生成の検査も、一緒に直す", options: { bullet: true, breakLine: true } }, { text: "各ゲームの個別の設計は、Cure-API の .com のフロントエンドページができてから", options: { bullet: true } }], { x: 0.5, y: 1.4, w: 9.0, h: 3.2, fontSize: 15, paraSpaceAfter: 10, objectName: "Next list" });
T(s, REST, { x: 0.5, y: 4.8, w: 9.0, h: 0.4, fontSize: 13, color: C.text2, objectName: "Rest" });
s.addNotes("次にあなたが決めることの一覧です。");

(async () => {
  const out = path.join(__dirname, "..", "play", "bcrn_deck.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();
