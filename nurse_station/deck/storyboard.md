# 台本と脚本: 第1章「碧の語り」(クリック 1〜25) と、第2〜8章の骨子

生成物: `deck/deck_plan.json` から `python nurse_station/deck/deck_plan.py` で作ります。手で直さず、JSON を直してください。

| クリック | 種別 | 話者 | 台本(セリフ) | 脚本(画面・動き) | ユーザーの入力 |
|---|---|---|---|---|---|
| 1 | image_only | (話者なし) | (なし) | 背景: card_table<br>画像のみ: logo_solitaire200<br>タイトルカード(英語ロゴ) | クリックで次へ |
| 2 | animation | (話者なし) | (なし) | 背景: canal_morning<br>動き: card_fan_in(600ms、札が画面の端から扇状に広がる)<br>札が扇のように広がる | クリックで次へ |
| 3 | narration | ルナ6(語り・ナビゲーター) | これは、碧という人の、静かな夜の話です。 | 背景: canal_morning | クリックで次へ |
| 4 | narration | ルナ6(語り・ナビゲーター) | 碧は、両親の仕事を、知らされずに育ちました。 | 背景: canal_morning | クリックで次へ |
| 5 | image_only | (話者なし) | (なし) | 背景: canal_morning<br>画像のみ: window_lights<br>灯りのともる窓のシルエット。文字なし | クリックで次へ |
| 6 | narration | 碧(gemBlue) | 夜になると、窓の灯りの数を、数える子でした。 | 背景: canal_morning | クリックで次へ |
| 7 | narration | 碧(gemBlue) | 数が合う日は、安心して眠れました。 | 背景: canal_morning | クリックで次へ |
| 8 | input | ルナ6(語り・ナビゲーター) | あなたにも、数えて安心する癖はありますか。書かなくて大丈夫です。 | 背景: canal_morning | 考えるだけ。入力も保存もなし。クリックで次へ |
| 9 | narration | 碧(gemBlue) | 家の話は、いつも途中で、別の話に変わりました。 | 背景: archive_hall | クリックで次へ |
| 10 | animation | (話者なし) | (なし) | 背景: archive_hall<br>動き: card_flip_question(600ms、札が裏返り、「?」が現れる)<br>裏返した札に「?」。ここで休む案内<br>休む案内を出す | クリックで次へ |
| 11 | narration | ルナ6(語り・ナビゲーター) | 知らされないことは、空白として、胸に残ります。 | 背景: archive_hall | クリックで次へ |
| 12 | narration | 碧(gemBlue) | 空白は、聞いてはいけない場所のように見えました。 | 背景: archive_hall | クリックで次へ |
| 13 | board | ルナ6(語り・ナビゲーター) | 札を二枚めくって、組み合わせてみましょう。 | 背景: archive_hall<br>札あそび: pairs_match | 札を2枚クリック(時間制限・点数・失敗の表示なし) |
| 14 | narration | 碧(gemBlue) | 親戚に、掘った側の人がいたと、後で聞きました。 | 背景: archive_hall | クリックで次へ |
| 15 | image_only | (話者なし) | (なし) | 背景: archive_hall<br>画像のみ: empty_chair<br>書庫の光の中の空の椅子。文字なし | クリックで次へ |
| 16 | narration | 碧(gemBlue) | 何も知らなかった私を、責めてよいのか、分かりません。 | 背景: archive_hall | クリックで次へ |
| 17 | pair_chat | ルナ6(語り・ナビゲーター) | ここで、碧の気持ちを、どう受け止めますか。 | 背景: archive_hall | 3つの返し方から1つ(同じ形・事前選択なし): そのまま聞く / 言い換えて返す / 休む |
| 18 | narration | ルナ6(語り・ナビゲーター) | 選んだ受け止め方は、この先の語りの調子にだけ使われます。 | 背景: archive_hall | クリックで次へ |
| 19 | narration | 碧(gemBlue) | 知らなかったことは、償いを免れる理由になるのか。 | 背景: archive_hall | クリックで次へ |
| 20 | animation | (話者なし) | (なし) | 背景: lagoon_night<br>動き: ink_ripple(800ms、水面に墨の波紋がゆっくり広がる)<br>水面に墨の波紋。点滅なし<br>休む案内を出す | クリックで次へ |
| 21 | narration | ルナ6(語り・ナビゲーター) | 答えは、ここでは出しません。置いておく場所を作ります。 | 背景: lagoon_night | クリックで次へ |
| 22 | board | ルナ6(語り・ナビゲーター) | 最初の一枚を、卓に置きましょう。 | 背景: card_table<br>札あそび: solitaire_lay | 見本の札(DEMO)を卓へクリックで置く |
| 23 | narration | 碧(gemBlue) | 札は、出どころの分かるものから、並べます。 | 背景: card_table | クリックで次へ |
| 24 | narration | ルナ6(語り・ナビゲーター) | 次の章で、紅という人に出会います。 | 背景: card_table | クリックで次へ |
| 25 | image_only | (話者なし) | (なし) | 背景: card_table<br>画像のみ: red_blue_cards<br>赤い札と青い札が並ぶ。章の終わり<br>休む案内を出す | クリックで次へ |

## 第2〜8章の骨子(各25クリック)

| 章 | 運河 | 幕 | 題 | 種別 | 札あそび | 必要な入力 | 動き | 画像のみ |
|---|---|---|---|---|---|---|---|---|
| ch2 | source | ki | 出どころを問う: 札と台帳 | narration, board, image_only | solitaire_lay: 台帳の主張を札にして置く | click, board_click | ledger_open | ledger_page |
| ch3 | test | sho | 工房の分業: 手が連なる | narration, animation, image_only | - | click, reflect | workshop_chain | workshop_court |
| ch4 | play | sho | 札遊び: ソリティアの一局 | board, narration | solitaire_lay: 8本の運河に札を置く一局(点数なし) | board_click, click | card_deal | - |
| ch5 | avatar | ten | 紅との出会い | pair_chat, narration | - | choice, click | two_cards_meet | red_blue_cards |
| ch6 | story | ten | 客人の比較: 体を見る流儀 | narration, board | pairs_match: 見方と枠組みを組み合わせる(効果の主張なし) | click, board_click, memo | frame_overlay | two_frames |
| ch7 | care | ketsu | いたわり: 休むことを選ぶ | pair_chat, narration | - | choice, reflect | lamp_dim | night_window |
| ch8 | rest | ketsu | 札を並べる: 今夜はここまで | board, narration, image_only | solitaire_lay: 出どころの分かる札だけ並べて終える | board_click, click | cards_settle | lagoon_dawn |

## 入力の種類

- `click`: クリックのみ
- `reflect`: 考えるだけ(入力も保存もしない)
- `choice`: 3択(同じ形・事前選択なし・休むを含む)
- `board_click`: 小さな札あそびのクリック(時間・点数・失敗表示なし)
- `memo`: 短いメモ(200字以内・この画面の中だけ・個人情報不可)

## 動き(すべて 0.8 秒以内・点滅なし・動きを減らす設定では切り替えのみ)

- `card_fan_in`: 札が画面の端から扇状に広がる(600ms)
- `card_flip_question`: 札が裏返り、「?」が現れる(600ms)
- `ink_ripple`: 水面に墨の波紋がゆっくり広がる(800ms)

## 札あそび

- `pairs_match`: 札を2枚めくって組み合わせる / 時間制限・点数・失敗の表示なし / いつでも休める
- `solitaire_lay`: 札は出どころの記録が USE のものだけ置ける(solitaire200) / この章の札は見本(DEMO) / 点数なし

## Keynote / PowerPoint

1クリック=1スライド。Keynote の「マジックムーブ」(PowerPoint なら「変形」)で、背景と札の移動をつなげる。動きを減らす設定の人には、同じ内容を静止画の切り替えで出す。
