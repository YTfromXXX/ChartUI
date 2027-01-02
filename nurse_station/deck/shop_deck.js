// Builds play/shop_interior_deck.pptx: the shop interior and a scene for the paper's appendix A (the poetic question of section 6).
// Everything is native shapes: no photo, no third-party picture, no likeness. The cast is FICTIONAL; "name cards" are empty labels.
// Usage:  NODE_PATH=<dir with pptxgenjs> SKILL_DIR=<pptx skill dir> node deck/shop_deck.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const SKILL_DIR = process.env.SKILL_DIR || fs.readdirSync("/root/.claude/skills/synced").map(d => path.join("/root/.claude/skills/synced", d, "pptx")).find(d => fs.existsSync(path.join(d, "scripts/apply_theme.js")));
const { applyTheme } = require(path.join(SKILL_DIR, "scripts/apply_theme.js"));

const THEME = {
  name: "RedShop", headFontFace: "Yu Gothic", bodyFontFace: "Yu Gothic",
  colors: { dk1: "1B1A2E", lt1: "FFFFFF", dk2: "7B2118", lt2: "F7EEE9", accent1: "C0392B", accent2: "2B5F8A", accent3: "3B6D3B", accent4: "D9A441", accent5: "6B4C9A", accent6: "8A6A4A", hlink: "2B5F8A", folHlink: "6B4C9A" },
};
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "紅の店の店内と、補遺A(§6 望遠鏡の背中)";
pres.author = "Sonnet Browser (fictional demo)";
const C = pres.SchemeColor;

pres.defineSlideMaster({ title: "LIGHT", background: { color: C.background1 }, slideNumber: { x: 9.2, y: 5.25, w: 0.5, h: 0.3, fontSize: 10, color: C.text2 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9, h: 0.8, fontSize: 30, bold: true, color: C.text1, align: "left", valign: "middle", margin: 0 }, text: "" } }] });
pres.defineSlideMaster({ title: "DARK", background: { color: C.text1 }, slideNumber: { x: 9.2, y: 5.25, w: 0.5, h: 0.3, fontSize: 10, color: C.background2 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9, h: 0.8, fontSize: 30, bold: true, color: C.background1, align: "left", valign: "middle", margin: 0 }, text: "" } }] });

const T = (s, text, o) => s.addText(text, Object.assign({ isTextBox: true, margin: 0, fontFace: "Yu Gothic", color: C.text1, valign: "top" }, o));
const R = (s, type, o) => s.addShape(type, o);
const S = pres.ShapeType;

// ---- 1. title
pres.addSection({ title: "導入" });
let s = pres.addSlide({ masterName: "DARK", sectionTitle: "導入" });
T(s, "補遺A  望遠鏡の背中", { x: 0.7, y: 1.5, w: 8.6, h: 1.0, fontSize: 40, bold: true, color: C.background1, objectName: "Title" });
T(s, "紅の店の店内で、§6 の詩的な設問を、ひとつの場面にする", { x: 0.7, y: 2.6, w: 8.6, h: 0.6, fontSize: 20, color: C.background2, objectName: "Subtitle" });
T(s, "Sonnet Browser 論文 補遺(デモ・創作。登場人物はすべて創作です)", { x: 0.7, y: 4.5, w: 8.6, h: 0.4, fontSize: 14, color: C.background2, objectName: "Caption" });
R(s, S.ellipse, { x: 7.3, y: 3.3, w: 1.8, h: 1.8, fill: { color: C.accent1, transparency: 40 }, line: { color: C.accent4, width: 2 }, objectName: "Motif large" });
R(s, S.ellipse, { x: 7.9, y: 3.9, w: 0.6, h: 0.6, fill: { color: C.accent4 }, objectName: "Motif small" });
s.addNotes("補遺Aの表紙。すべて図形で描いた絵で、写真は使っていません。登場人物は創作です。");

// ---- 2. interior
pres.addSection({ title: "店内" });
s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "店内" });
s.addText("店内: 紅の店", { placeholder: "title" });
R(s, S.rect, { x: 0.5, y: 1.3, w: 5.8, h: 2.9, fill: { color: C.background2 }, objectName: "Wall" });
R(s, S.rect, { x: 0.5, y: 4.2, w: 5.8, h: 0.9, fill: { color: C.accent6 }, objectName: "Floor" });
R(s, S.rect, { x: 0.8, y: 2.45, w: 1.9, h: 0.08, fill: { color: C.accent6 }, objectName: "Shelf 1" });
[[1.0, C.accent3], [1.6, C.accent1], [2.2, C.accent2]].forEach(([x, c], i) => {
  R(s, S.ellipse, { x: x, y: 1.95, w: 0.4, h: 0.4, fill: { color: c }, line: { color: C.text2, width: 1 }, objectName: "Wig stand head " + (i + 1) });
  R(s, S.rect, { x: x + 0.19, y: 2.35, w: 0.02, h: 0.1, fill: { color: C.text2 }, objectName: "Wig stand pole " + (i + 1) });
});
R(s, S.rect, { x: 0.8, y: 3.3, w: 1.9, h: 0.08, fill: { color: C.accent6 }, objectName: "Shelf 2" });
[1.0, 1.6, 2.2].forEach((x, i) => R(s, S.roundRect, { x: x, y: 2.85, w: 0.4, h: 0.45, rectRadius: 0.05, fill: { color: C.background1 }, line: { color: C.accent1, width: 1 }, objectName: "Empty card box " + (i + 1) }));
R(s, S.ellipse, { x: 4.9, y: 1.55, w: 1.0, h: 1.5, fill: { color: C.background1 }, line: { color: C.accent4, width: 4 }, objectName: "Mirror" });
R(s, S.roundRect, { x: 4.3, y: 3.5, w: 1.9, h: 0.75, rectRadius: 0.08, fill: { color: C.accent6 }, objectName: "Counter" });
R(s, S.line, { x: 4.45, y: 1.3, w: 0, h: 0.5, line: { color: C.text2, width: 1.5 }, objectName: "Lamp cord" });
R(s, S.triangle, { x: 4.2, y: 1.8, w: 0.5, h: 0.35, fill: { color: C.accent4 }, objectName: "Lamp shade" });
[-0.18, 0, 0.18].forEach((dx, i) => R(s, S.roundRect, { x: 3.27 + dx + 0.3, y: 2.0 + (i % 2) * 0.12, w: 0.07, h: 0.5, rectRadius: 0.03, fill: { color: C.accent1 }, objectName: "Wig coil " + (i + 1) }));
R(s, S.ellipse, { x: 3.3, y: 2.5, w: 0.5, h: 0.55, fill: { color: C.accent1 }, objectName: "gemRed head (faceless)" });
R(s, S.triangle, { x: 3.05, y: 3.05, w: 1.0, h: 1.3, fill: { color: C.accent1 }, objectName: "gemRed dress" });
T(s, "絵は、すべて図形で描いた、顔のない影絵です。写真も、他社の絵も、使っていません。", { x: 6.7, y: 1.4, w: 2.8, h: 1.2, fontSize: 14, objectName: "Caption 1" });
T(s, "棚の空の札の箱は、「登録前」のまま。お団子と、巻きと、流れは、ことばで決まります。", { x: 6.7, y: 2.7, w: 2.8, h: 1.3, fontSize: 14, objectName: "Caption 2" });
T(s, "紅の髪は、高く立ち上がる巻きと、赤の色合い。", { x: 6.7, y: 4.1, w: 2.8, h: 0.8, fontSize: 14, bold: true, color: C.accent1, objectName: "Caption 3" });
s.addNotes("店の内装は、壁、床、棚、空の札の箱、鏡、カウンター、つり下げ灯、紅の影絵。すべてコードで描いた図形で、写真は使っていません。");

// ---- 2b. gemRed's profile: the portrait drawn in code, and the story
s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "店内" });
s.addText("紅のプロフィール(1)", { placeholder: "title" });
s.addImage({ path: path.join(__dirname, "..", "play", "gemred_portrait.png"), x: 0.5, y: 1.2, w: 3.3, h: 4.04, altText: "紅の肖像(コードで描いた絵)。黒と赤の二色の髪、後ろに黒いお団子と金の飾り、ピンクの前髪、片側に花の飾り。左の目は灰色、右の目は青。頬に小さなピンクの蝶結びの印。耳は尖り、紅玉のような赤い羽根に金の筋。紺に金の唐草の高い襟と、赤い石の飾り。肩から上だけの絵。", objectName: "gemRed portrait" });
T(s, "絵から読める特徴(ことば)", { x: 4.2, y: 1.2, w: 5.3, h: 0.4, fontSize: 18, bold: true, color: C.accent1, objectName: "Feature head" });
T(s, [
  { text: "髪: 黒と赤の二色。後ろに黒いお団子と、金の細かい飾り", options: { bullet: true, breakLine: true } },
  { text: "前髪はピンク。片側に、花の飾り", options: { bullet: true, breakLine: true } },
  { text: "目: 左は灰色、右は青", options: { bullet: true, breakLine: true } },
  { text: "頬に、小さなピンクの蝶結びの印。耳は尖っている", options: { bullet: true, breakLine: true } },
  { text: "羽根: 紅玉のような赤に、金の筋", options: { bullet: true, breakLine: true } },
  { text: "襟: 紺に金の唐草。赤い石の飾り", options: { bullet: true } },
], { x: 4.2, y: 1.7, w: 5.3, h: 2.9, fontSize: 14, paraSpaceAfter: 6, objectName: "Feature list" });
T(s, "この絵は、コードで描いたオリジナルです。写真や、第三者の絵は使っていません。視覚に頼らない人にも伝わるよう、絵には、ことばの説明(代替テキスト)を付けています。", { x: 4.2, y: 4.55, w: 5.3, h: 0.7, fontSize: 11, color: C.text2, objectName: "Picture note" });
s.addNotes("紅の肖像と、絵から読める特徴。絵はコードで描いたオリジナルで、肩から上だけです。体や肌の露出はありません。視覚に頼らない人にも伝わるよう、絵に代替テキストを付けました。");

s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "店内" });
s.addText("紅の物語(設定・創作)", { placeholder: "title" });
const story = [
  ["役", "髪と、ウィッグの店の主。紅玉の羽根をもつ、大人の妖精。", C.accent1],
  ["願い", "棚の空の札の箱を、一枚ずつ満たす。見えないものを、見える形で置く。", C.accent2],
  ["弱さ", "人の髪を見ると、つい比べてしまう。嫉妬に名前はつけるが、行動にはしない。", C.accent5],
  ["口ぐせ", "「形は、ことばで決めるのよ」", C.accent3],
];
story.forEach(([head, body, col], i) => {
  const x = 0.5 + (i % 2) * 4.6, y = 1.3 + Math.floor(i / 2) * 1.55;
  R(s, S.roundRect, { x: x, y: y, w: 4.3, h: 1.4, rectRadius: 0.1, fill: { color: C.background2 }, shadow: { type: "outer", color: "000000", opacity: 0.15, blur: 4, offset: 2, angle: 90 }, objectName: "Story card " + (i + 1) });
  R(s, S.ellipse, { x: x + 0.2, y: y + 0.2, w: 0.5, h: 0.5, fill: { color: col }, objectName: "Story badge " + (i + 1) });
  T(s, head, { x: x + 0.9, y: y + 0.2, w: 3.2, h: 0.4, fontSize: 16, bold: true, objectName: "Story head " + (i + 1) });
  T(s, body, { x: x + 0.9, y: y + 0.65, w: 3.2, h: 0.7, fontSize: 12, color: C.text2, objectName: "Story text " + (i + 1) });
});
T(s, "関係: 案内役は、落ち着かせる人。藍は、星を見る友人。紫は、花の店の相棒。毎朝、曇った鏡の前で髪を結い直す。鏡は、見えない誰かの背中を映す。", { x: 0.5, y: 4.5, w: 9.0, h: 0.7, fontSize: 13, objectName: "Relations" });
s.addNotes("紅の物語の設定です(創作)。嫉妬は、名前をつけるだけで、行動にはしません。曇った鏡の場面は、§6の望遠鏡の背中につながります。");

// ---- 3. cast
s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "店内" });
s.addText("店に集まる人たち(創作)", { placeholder: "title" });
const cast = [
  ["紅(gemRed)", "店の主。髪の形と色を、ことばで決める。顔のない影絵。", C.accent1],
  ["アシスタント SUPERGENESIS-xlv", "創作の案内役。議長の代わりではなく、署名もしない。", C.accent2],
  ["トム＝サイエンス教授の友人たち", "藍(星を見る人)、灰(数える人)、朱(標本を作る人)。すべて創作。", C.accent3],
  ["呼び名の札 ×2", "あなたが名前を書く、空の札。見た目・台詞・能力は、使わない。", C.accent5],
];
cast.forEach(([name, desc, col], i) => {
  const x = 0.5 + (i % 2) * 4.6, y = 1.4 + Math.floor(i / 2) * 1.85;
  R(s, S.roundRect, { x: x, y: y, w: 4.3, h: 1.65, rectRadius: 0.1, fill: { color: C.background2 }, shadow: { type: "outer", color: "000000", opacity: 0.15, blur: 4, offset: 2, angle: 90 }, objectName: "Card " + (i + 1) });
  R(s, S.ellipse, { x: x + 0.2, y: y + 0.25, w: 0.6, h: 0.6, fill: { color: col }, objectName: "Badge " + (i + 1) });
  T(s, name, { x: x + 1.0, y: y + 0.2, w: 3.1, h: 0.55, fontSize: 16, bold: true, objectName: "Card name " + (i + 1) });
  T(s, desc, { x: x + 1.0, y: y + 0.8, w: 3.1, h: 0.75, fontSize: 12, color: C.text2, objectName: "Card text " + (i + 1) });
});
s.addNotes("登場人物はすべて創作です。実在の人物は出ません。呼び名の札は空で、あなたが名前を書く枠です。漫画作品のキャラクターの見た目、台詞、能力は使いません。案内役の名前のうち、実在の団体を指す語は外しました。");

// ---- 4. the telescope scene
pres.addSection({ title: "§6" });
s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "§6" });
s.addText("§6 望遠鏡を覗く人の背中", { placeholder: "title" });
R(s, S.rect, { x: 0.5, y: 1.3, w: 5.6, h: 3.8, fill: { color: C.text1 }, objectName: "Night" });
[[1.0, 1.7], [2.2, 1.5], [3.6, 1.9], [4.9, 1.6], [5.5, 2.2]].forEach(([x, y], i) => R(s, S.ellipse, { x: x, y: y, w: 0.1, h: 0.1, fill: { color: C.accent4 }, objectName: "Star " + (i + 1) }));
R(s, S.rect, { x: 1.75, y: 2.3, w: 2.3, h: 0.22, rotate: -25, fill: { color: C.accent6 }, objectName: "Telescope" });
R(s, S.ellipse, { x: 1.55, y: 2.6, w: 0.5, h: 0.55, fill: { color: C.text2 }, line: { color: C.background2, width: 1 }, objectName: "Observer head (back)" });
R(s, S.roundRect, { x: 1.35, y: 3.2, w: 0.9, h: 1.3, rectRadius: 0.2, fill: { color: C.text2 }, line: { color: C.background2, width: 1 }, objectName: "Observer back" });
R(s, S.ellipse, { x: 0.78, y: 3.4, w: 0.35, h: 0.4, fill: { color: C.accent1 }, objectName: "Watcher head (back)" });
R(s, S.roundRect, { x: 0.62, y: 3.85, w: 0.65, h: 0.95, rectRadius: 0.15, fill: { color: C.accent1 }, objectName: "Watcher back" });
T(s, "見える顔の数", { x: 6.5, y: 1.4, w: 3.0, h: 0.4, fontSize: 16, color: C.text2, objectName: "Stat label" });
T(s, "0", { x: 6.5, y: 1.8, w: 3.0, h: 1.4, fontSize: 80, bold: true, color: C.accent1, objectName: "Stat" });
T(s, "背中を見る人には、覗く人の顔は見えない。何人並んでも、誰の顔も、前の人には見えない。", { x: 6.5, y: 3.3, w: 3.0, h: 1.6, fontSize: 14, objectName: "Explanation" });
s.addNotes("§6の設問の私なりの読み方。背中を見る人には顔が見えないので、顔の数は0。列にしても同じ。読み方が合っているかは、あなたの意見で直します。");

// ---- 4b. one picture (an original drawing made in code)
s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "§6" });
s.addText("窓の外の丘(絵)", { placeholder: "title" });
s.addImage({ path: path.join(__dirname, "..", "play", "shop_window_art.png"), x: 0.5, y: 1.3, w: 5.55, h: 3.57, altText: "店の窓の外の夜の丘。望遠鏡を覗く人の背中と、それを見る人の背中。顔はありません。コードで描いたオリジナルの絵。", objectName: "Window picture" });
T(s, "店の窓から見える、夜の丘。望遠鏡を覗く人と、その背中を見る人。どちらも、顔のない影絵です。", { x: 6.4, y: 1.4, w: 3.1, h: 1.6, fontSize: 14, objectName: "Picture caption 1" });
T(s, "この絵は、コードで描いたオリジナルです。写真や、第三者の絵は、使っていません。", { x: 6.4, y: 3.2, w: 3.1, h: 1.4, fontSize: 14, color: C.text2, objectName: "Picture caption 2" });
s.addNotes("店の窓の外の絵。コードで描いたオリジナルで、写真や第三者の絵は使っていません。顔のない影絵です。");

// ---- 5. beyond dark matter
s = pres.addSlide({ masterName: "DARK", sectionTitle: "§6" });
s.addText("ダークマターの奥にあるデザイン", { placeholder: "title" });
[[1.2, 3.0], [2.2, 2.4], [3.2, 1.8]].forEach(([d, y], i) => R(s, S.ellipse, { x: 2.5 - d / 2 * 1.15, y: 3.3 - d / 2 * 1.15, w: d * 1.15, h: d * 1.15, fill: { color: C.accent5, transparency: 100 }, line: { color: C.accent5, width: 1.5, dashType: "dash" }, objectName: "Dark ring " + (i + 1) }));
R(s, S.ellipse, { x: 2.4, y: 3.2, w: 0.2, h: 0.2, fill: { color: C.accent4 }, objectName: "Visible point" });
T(s, "光では見えないものを、見える形で決めつけない。", { x: 5.0, y: 1.5, w: 4.5, h: 1.0, fontSize: 22, bold: true, color: C.background1, objectName: "Message" });
T(s, "宇宙のエネルギーのおよそ27%が、ダークマターと推定される(一般の知識・未確認)。見えないから、置かずにおく、という設計の心得として読む。", { x: 5.0, y: 2.7, w: 4.5, h: 1.8, fontSize: 14, color: C.background2, objectName: "Body" });
s.addNotes("ダークマターの割合は、一般の知識として書きました。この資料では、確かめていません。");

// ---- 6. a short scene (two slides; the words are the owner's own wording; the braces are the owner's)
pres.addSection({ title: "場面" });
const sceneSlide = (title, rows) => {
  const sl = pres.addSlide({ masterName: "LIGHT", sectionTitle: "場面" });
  sl.addText(title, { placeholder: "title" });
  rows.forEach(([who, col, txt], i) => {
    const y = 1.4 + i * 1.25;
    R(sl, S.roundRect, { x: 0.5, y: y, w: 1.5, h: 0.46, rectRadius: 0.2, fill: { color: col }, objectName: "Speaker " + (i + 1) });
    T(sl, who, { x: 0.5, y: y, w: 1.5, h: 0.46, fontSize: 13, bold: true, color: C.background1, align: "center", valign: "middle", objectName: "Speaker name " + (i + 1) });
    T(sl, txt, { x: 2.2, y: y, w: 7.3, h: 1.1, fontSize: 15, objectName: "Line " + (i + 1) });
  });
  sl.addNotes("あなたが書き直した台詞を、そのまま載せました。{ } の部分も、そのままです。誰も急がせない、やわらかい場面です。");
};
sceneSlide("店内の一場面(1)", [
  ["紅", C.accent1, "今日の鏡は、少し曇っていますね。{お買い物の予定でも済ましてしまおうかしら。}"],
  ["案内役", C.accent2, "曇りは、拭けば晴れます。見えないものは、拭けません。{一緒にお買い物を仕入れる作業を手伝いましょうか?}。"],
  ["藍", C.accent3, "望遠鏡の人は、背中を向いて何か作業をしているようです。{私達も早く用事を済まして出かける準備を整えましょう。}"],
]);
sceneSlide("店内の一場面(2)", [
  ["紅", C.accent1, "作業をみる背中は私の顔も、向こうの顔もまるで関係なし、ここからは遠くて見えないけれど望遠鏡で何やら探している様子。"],
  ["呼び名の札", C.accent5, "{一緒にお買い物についていきましょうか?}{それとも、ここでお店の会計に関する準備を進めておきましょうか?}"],
  ["案内役", C.accent2, "{望遠鏡の方々}は見たいものと。お買い物を用意する為のお店を用意いたしましょう。そうすれば私達の姿が、しっかりと遠くからでも確認することができるでしょう"],
]);

// ---- 6b. the '=' placement of fairies in mixed reality (a plan) and the symbol guide
pres.addSection({ title: "＝" });
s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "＝" });
s.addText("＝ のように、MR 空間に置く", { placeholder: "title" });
R(s, S.rect, { x: 0.5, y: 1.3, w: 5.4, h: 3.7, fill: { color: C.text1 }, objectName: "MR stage" });
[2.2, 3.4].forEach((y, r) => [0, 1, 2, 3, 4].forEach(i => {
  const x = 1.0 + i * 0.95;
  R(s, S.ellipse, { x: x + 0.14, y: y, w: 0.3, h: 0.3, fill: { color: C.accent1 }, objectName: "Fairy head " + (r * 5 + i + 1) });
  R(s, S.triangle, { x: x, y: y + 0.32, w: 0.58, h: 0.5, fill: { color: C.accent1 }, objectName: "Fairy body " + (r * 5 + i + 1) });
  R(s, S.triangle, { x: x - 0.14, y: y + 0.36, w: 0.22, h: 0.36, rotate: 290, fill: { color: C.accent4 }, objectName: "Fairy wing L " + (r * 5 + i + 1) });
  R(s, S.triangle, { x: x + 0.5, y: y + 0.36, w: 0.22, h: 0.36, rotate: 70, fill: { color: C.accent4 }, objectName: "Fairy wing R " + (r * 5 + i + 1) });
}));
T(s, "2 列 × 5 体。間隔 0.30 m、列の間 0.40 m、目の高さ 1.5 m、前方 2 m。同じ長さの 2 本の列で、＝ に見える。", { x: 6.2, y: 1.4, w: 3.3, h: 1.6, fontSize: 14, objectName: "MR spec" });
T(s, "顔のない影絵です。点滅や速い動きは、使いません。音声の説明を付けます。", { x: 6.2, y: 3.1, w: 3.3, h: 1.0, fontSize: 14, color: C.text2, objectName: "MR comfort" });
T(s, "実機では、試していません(計画)。", { x: 6.2, y: 4.3, w: 3.3, h: 0.6, fontSize: 14, bold: true, color: C.accent1, objectName: "MR status" });
s.addNotes("＝ の形に、フェアリーを2列で置く計画です。座標は play/ios_release_plan.json にあります。実機では試していません。");

s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "＝" });
s.addText("記号の手引き", { placeholder: "title" });
const sym = [["記号", "やさしい意味"], ["＝", "同じ。左と右(上と下)が、等しいこと"], ["⌈x⌉", "x 以上で、いちばん小さい整数(切り上げ)"], ["∀", "すべての、どの…でも"], ["∈ ℕ", "自然数(1, 2, 3 …)の仲間である"], ["⇔", "たがいに同じ意味(必要十分)"], ["12 | n", "n は、12 で割り切れる"], ["+ と −", "蛇は +、木は −。向かい合う 2 つの向き"], ["010 と 101", "花と髪。0 と 1 を入れ替えた、たがいの補数"], ["2^n", "2 を n 回かけた数。量子ビット n 個の状態の数"], ["Σ", "たし算の合計"]];
s.addTable(sym.map((row, i) => row.map((c) => ({ text: c, options: { bold: i === 0, color: i === 0 ? C.background1 : C.text1, fill: { color: i === 0 ? C.accent2 : (i % 2 ? C.background2 : C.background1) }, fontFace: "Yu Gothic", fontSize: 13 } }))), { x: 0.5, y: 1.3, w: 9.0, colW: [2.0, 7.0], rowH: 0.33, border: { type: "solid", color: C.background2, pt: 0.5 }, objectName: "Symbol table" });
s.addNotes("難しい記号のやさしい意味の一覧です。親族や人物の関係を表す記号ではありません。");

// ---- 7. lines drawn and next
pres.addSection({ title: "線引き" });
s = pres.addSlide({ masterName: "LIGHT", sectionTitle: "線引き" });
s.addText("使っていないものと、次の一歩", { placeholder: "title" });
T(s, "使っていないもの", { x: 0.5, y: 1.3, w: 4.3, h: 0.4, fontSize: 18, bold: true, color: C.accent1, objectName: "Left head" });
T(s, [
  { text: "写真や他社の絵(すべて図形で描いた)", options: { bullet: true, breakLine: true } },
  { text: "漫画作品の人物の見た目・台詞・能力", options: { bullet: true, breakLine: true } },
  { text: "実在の人物と、実在の団体の主張", options: { bullet: true, breakLine: true } },
  { text: "急がせる言葉(期限、残りわずか、催促)", options: { bullet: true } },
], { x: 0.5, y: 1.8, w: 4.3, h: 2.6, fontSize: 14, paraSpaceAfter: 8, objectName: "Left list" });
T(s, "次の一歩(あなたの決定)", { x: 5.2, y: 1.3, w: 4.3, h: 0.4, fontSize: 18, bold: true, color: C.accent2, objectName: "Right head" });
T(s, [
  { text: "呼び名の札に、名前を書く", options: { bullet: true, breakLine: true } },
  { text: "場面の台詞を、あなたが書き足す", options: { bullet: true, breakLine: true } },
  { text: "§6 の読み方(顔の数は0)が合っているか、決める", options: { bullet: true } },
], { x: 5.2, y: 1.8, w: 4.3, h: 2.6, fontSize: 14, paraSpaceAfter: 8, objectName: "Right list" });
T(s, "休んでもかまいません。", { x: 0.5, y: 4.7, w: 9, h: 0.4, fontSize: 13, color: C.text2, objectName: "Rest" });
s.addNotes("使っていないものと、次にあなたが決めることの一覧です。");

(async () => {
  const out = path.join(__dirname, "..", "play", "shop_interior_deck.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();
