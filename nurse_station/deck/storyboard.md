# 台本と脚本: 第1章「碧の語り」(1〜25)、第2章「出どころを問う」(26〜50)、第3章「工房の分業」(51〜75)、第4章「札遊び」(76〜100)、第5〜8章の骨子

生成物: `deck/deck_plan.json` から `python nurse_station/deck/deck_plan.py` で作ります。手で直さず、JSON を直してください。

## 第1章 碧の語り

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

## 第2章 出どころを問う: 札と台帳

| クリック | 種別 | 話者 | 台本(セリフ) | 脚本(画面・動き) | ユーザーの入力 |
|---|---|---|---|---|---|
| 26 | image_only | (話者なし) | (なし) | 背景: archive_hall<br>画像のみ: ch2_title<br>章の題だけの札「第2章 出どころを問う」。背景は書庫 | クリックで次へ |
| 27 | narration | ルナ6(語り・ナビゲーター) | 書庫の天気予報です(デモ)。くもりのち、晴れ間。 | 背景: archive_hall<br>天気(DEMO表示) | クリックで次へ |
| 28 | image_only | (話者なし) | (なし) | 背景: archive_hall<br>画像のみ: weather_map_demo<br>天気(DEMO表示)<br>天気地図の枠。DEMOの表示を常に出す。提供元の地図は未連携 | クリックで次へ |
| 29 | narration | ルナ6(語り・ナビゲーター) | 天気は変わります。確かめてから、信じましょう。 | 背景: archive_hall | クリックで次へ |
| 30 | animation | (話者なし) | (なし) | 背景: archive_hall<br>動き: ledger_open(800ms、帳面がゆっくり開く)<br>帳面がゆっくり開く。休む案内を出す<br>休む案内を出す | クリックで次へ |
| 31 | image_only | (話者なし) | (なし) | 背景: archive_hall<br>画像のみ: ledger_page<br>罫線と空欄だけの帳面のページ。文字なし | クリックで次へ |
| 32 | narration | 碧(gemBlue) | ここに記録がありました。誰が、どこから来たかを書く帳面です。 | 背景: archive_hall | クリックで次へ |
| 33 | narration | ルナ6(語り・ナビゲーター) | 主張には、出どころが要ります。札にして、並べてみましょう。 | 背景: card_table | クリックで次へ |
| 34 | board | ルナ6(語り・ナビゲーター) | 最初の札は、報告だけで、まだ開いていません。 | 背景: card_table<br>札あそび: solitaire_lay | 見本の札(DEMO)を卓へクリックで置く |
| 35 | narration | ルナ6(語り・ナビゲーター) | 開いていない出典は、確かめたことには、なりません。 | 背景: card_table | クリックで次へ |
| 36 | pair_chat | ルナ6(語り・ナビゲーター) | 最初の曲の雰囲気を選んでください。曲そのものは、まだ選びません。 | 背景: card_table | 3つから1つ(同じ形・事前選択なし)。曲名や音源は扱わない: 静かな曲 / ゆっくりした曲 / 休む |
| 37 | narration | ルナ6(語り・ナビゲーター) | 選んだ雰囲気は、音楽の候補を選ぶときのメモです。保存はしません。 | 背景: card_table | クリックで次へ |
| 38 | narration | 碧(gemBlue) | 題名を変えれば、絵は変わるのでしょうか。 | 背景: workshop_court | クリックで次へ |
| 39 | animation | (話者なし) | (なし) | 背景: workshop_court<br>動き: label_swap(600ms、額の下の題名札が入れ替わる(絵は動かない))<br>額の下の題名札が、別の札に入れ替わる(題名A→題名B)。絵は動かない | クリックで次へ |
| 40 | narration | ルナ6(語り・ナビゲーター) | 記録では、絵は残り題名が変わったと報告されます(資料により異なる)。 | 背景: workshop_court<br>休む案内を出す | クリックで次へ |
| 41 | board | ルナ6(語り・ナビゲーター) | 札を2枚めくって、主張と出どころを組み合わせましょう。 | 背景: card_table<br>札あそび: pairs_match | 札を2枚クリック(時間制限・点数・失敗の表示なし) |
| 42 | narration | 碧(gemBlue) | 出どころを聞かずに持ち込んだものは、名前を呼べません。 | 背景: card_table | クリックで次へ |
| 43 | image_only | (話者なし) | (なし) | 背景: card_table<br>画像のみ: blank_card<br>何も書かれていない札。文字なし | クリックで次へ |
| 44 | narration | ルナ6(語り・ナビゲーター) | 探しても見つからなかったことは、空白の札として置きます。 | 背景: card_table | クリックで次へ |
| 45 | animation | (話者なし) | (なし) | 背景: card_table<br>動き: card_settle(600ms、札が卓に落ち着く)<br>札が卓にそっと落ち着く | クリックで次へ |
| 46 | input | ルナ6(語り・ナビゲーター) | あなたが、確かめてから信じることは何ですか。書かなくて大丈夫です。 | 背景: card_table | 考えるだけ。入力も保存もなし。クリックで次へ |
| 47 | narration | ルナ6(語り・ナビゲーター) | もう一度、天気予報です(デモ)。書庫は、静かに晴れています。 | 背景: archive_hall<br>天気(DEMO表示) | クリックで次へ |
| 48 | image_only | (話者なし) | (なし) | 背景: archive_hall<br>画像のみ: route_hud<br>道の絵と現在位置(クリック48/200)。状態は「道なり・休憩中・一時停止」のどれか。評価の言葉は使わない | クリックで次へ |
| 49 | narration | ルナ6(語り・ナビゲーター) | 次のクリックで50。200のうちの、4分の1です。 | 背景: archive_hall | クリックで次へ |
| 50 | image_only | (話者なし) | (なし) | 背景: card_table<br>画像のみ: ch2_end<br>休憩所の札<br>休む案内を出す | クリックで次へ |

## 第3章 工房の分業: 手が連なる

| クリック | 種別 | 話者 | 台本(セリフ) | 脚本(画面・動き) | ユーザーの入力 |
|---|---|---|---|---|---|
| 51 | image_only | (話者なし) | (なし) | 背景: workshop_court<br>画像のみ: ch3_title<br>章の題だけの札「第3章 工房の分業」 | クリックで次へ |
| 52 | narration | ルナ6(語り・ナビゲーター) | 第3章です。絵は、一人の手では、できませんでした。 | 背景: workshop_court | クリックで次へ |
| 53 | animation | (話者なし) | (なし) | 背景: workshop_court<br>動き: hands_pass(800ms、筆が手から手へ渡る(絵は動かない))<br>筆が、弟子から職人へ、手から手へ渡る。絵は動かない | クリックで次へ |
| 54 | narration | 碧(gemBlue) | 工房には、粉と膠と、夜明け前の光がありました。 | 背景: workshop_court | クリックで次へ |
| 55 | image_only | (話者なし) | (なし) | 背景: workshop_court<br>画像のみ: workshop_benches<br>作業台が並ぶ工房の絵。人物なし、文字なし | クリックで次へ |
| 56 | narration | ルナ6(語り・ナビゲーター) | 【報告あり・未確認】ベッリーニは、多くの弟子を育てたと伝わります。 | 背景: workshop_court | クリックで次へ |
| 57 | narration | オルソ親方(架空・工房の親方の代役) | 下塗りは弟子、顔は私。仕上げは、二人で見る。 | 背景: workshop_court | クリックで次へ |
| 58 | pair_chat | ルナ6(語り・ナビゲーター) | 工房の、どの机を見に行きますか。 | 背景: workshop_court | 3つから1つ(同じ形・事前選択なし): 下塗りの机 / 木版の台 / 休む |
| 59 | narration | ジュスト(架空・刷りの弟子) | 同じ図を、十枚。十枚目まで、同じ線で刷れます。 | 背景: workshop_court | クリックで次へ |
| 60 | animation | (話者なし) | (なし) | 背景: workshop_court<br>動き: print_run(800ms、同じ札が十枚、静かに積み重なる)<br>同じ札が十枚、静かに積み重なる。休む案内を出す<br>休む案内を出す | クリックで次へ |
| 61 | narration | ビアンカ(架空・木版の彫り師) | 彫るのは私です。線を一本誤れば、全部が誤ります。 | 背景: workshop_court | クリックで次へ |
| 62 | board | ルナ6(語り・ナビゲーター) | 札を組み合わせて、工房の分業を並べましょう。 | 背景: card_table<br>札あそび: pairs_match | 札を2枚クリック(時間制限・点数・失敗の表示なし) |
| 63 | narration | ルナ6(語り・ナビゲーター) | 手が連なると、誰の作品と呼べばよいのでしょう。 | 背景: card_table | クリックで次へ |
| 64 | image_only | (話者なし) | (なし) | 背景: card_table<br>画像のみ: signature_plate<br>何も刻まれていない名札。文字なし | クリックで次へ |
| 65 | narration | 碧(gemBlue) | 名前が一つなら、責任も一つに、見えてしまいます。 | 背景: card_table | クリックで次へ |
| 66 | input | ルナ6(語り・ナビゲーター) | あなたが誰かと作ったものに、名前はいくつ要りますか。 | 背景: card_table | 考えるだけ。入力も保存もなし。クリックで次へ |
| 67 | narration | ルナ6(語り・ナビゲーター) | 【報告あり・未確認】ティツィアーノも、ベッリーニに学んだとされます。 | 背景: workshop_court | クリックで次へ |
| 68 | animation | (話者なし) | (なし) | 背景: workshop_court<br>動き: lineage_lines(800ms、師から弟子へ細い線が枝分かれして伸びる)<br>師から弟子へ、細い線が枝分かれして伸びる | クリックで次へ |
| 69 | narration | 碧(gemBlue) | 教わった線は、次の手に、渡っていきます。 | 背景: workshop_court | クリックで次へ |
| 70 | board | ルナ6(語り・ナビゲーター) | 見本の札を、卓に置きましょう。 | 背景: card_table<br>札あそび: solitaire_lay<br>休む案内を出す | 見本の札(DEMO)を卓へクリックで置く |
| 71 | narration | ルナ6(語り・ナビゲーター) | 分業は速さを生み、責任の置き場を、見えにくくします。 | 背景: card_table | クリックで次へ |
| 72 | narration | 客人 | 道具が違えば、分け方も違います。各地の工房を比べましょう。 | 背景: archive_hall | クリックで次へ |
| 73 | image_only | (話者なし) | (なし) | 背景: archive_hall<br>画像のみ: two_workshops<br>東と西の作業台が並ぶ。人物なし、文字なし | クリックで次へ |
| 74 | narration | ルナ6(語り・ナビゲーター) | 次は、札あそびの一局です。 | 背景: card_table | クリックで次へ |
| 75 | image_only | (話者なし) | (なし) | 背景: card_table<br>画像のみ: ch3_end<br>休憩所の札<br>休む案内を出す | クリックで次へ |

## 第4章 札遊び: 修道士と四匹の猫

| クリック | 種別 | 話者 | 台本(セリフ) | 脚本(画面・動き) | ユーザーの入力 |
|---|---|---|---|---|---|
| 76 | image_only | (話者なし) | (なし) | 背景: card_table<br>画像のみ: ch4_title<br>章の題だけの札「第4章 札遊び」 | クリックで次へ |
| 77 | narration | ルナ6(語り・ナビゲーター) | 【創作】修道士と四匹の猫の卓です。実在の人物の再現ではありません。 | 背景: card_table | クリックで次へ |
| 78 | image_only | (話者なし) | (なし) | 背景: card_table<br>画像のみ: cat_table<br>札の卓を囲む四匹の猫のシルエットと、修道士の机。文字なし | クリックで次へ |
| 79 | narration | スノウ(架空の白猫) | また、同じ札を並べているのね。ルーチョ。 | 背景: card_table | クリックで次へ |
| 80 | narration | ルーチョ修道士(架空・帳面の修道士) | 並べ直すと、見えるものが変わるのだよ、スノウ。 | 背景: card_table<br>休む案内を出す | クリックで次へ |
| 81 | narration | レオ(架空の獅子風の猫) | 我が輩は獅子の猫、レオ。星まで、吠えて行こう。 | 背景: card_table | クリックで次へ |
| 82 | narration | スノウ(架空の白猫) | 星へ行くのに、近道はないって、セネカが言っていたわ。 | 背景: card_table | クリックで次へ |
| 83 | narration | ルナ6(語り・ナビゲーター) | 【報告あり・未確認】『狂えるヘルクレス』に、楽な星への道はない、とあります。 | 背景: card_table | クリックで次へ |
| 84 | narration | ルーチョ修道士(架空・帳面の修道士) | Non est ad astra mollis e terris via. | 背景: card_table | クリックで次へ |
| 85 | narration | ペトラ(架空の茶トラ猫) | 楽な道はない、という意味ね。だから、帳面をつけるの。 | 背景: card_table | クリックで次へ |
| 86 | animation | (話者なし) | (なし) | 背景: lagoon_night<br>動き: star_rise(800ms、星がゆっくり昇る)<br>卓の上に、星がゆっくり昇る。点滅なし | クリックで次へ |
| 87 | narration | ヨナ(架空の黒白猫) | ……箱の中から。時間だけは、私たちのものだって。 | 背景: lagoon_night | クリックで次へ |
| 88 | narration | ルナ6(語り・ナビゲーター) | 【報告あり・未確認】セネカの手紙1に、時間だけが私たちのもの、とあります。 | 背景: lagoon_night | クリックで次へ |
| 89 | board | ルナ6(語り・ナビゲーター) | 札に、星の一語を置いてみましょう。 | 背景: card_table<br>札あそび: solitaire_lay | 見本の札(DEMO)を卓へクリックで置く |
| 90 | narration | レオ(架空の獅子風の猫) | マルコ様の獅子として言おう。旅は、海の向こうの街から始まった。 | 背景: archive_hall<br>休む案内を出す | クリックで次へ |
| 91 | narration | ルナ6(語り・ナビゲーター) | 【報告あり・未確認】伝承では、マルコはアレクサンドリア教会の創設者です。 | 背景: archive_hall | クリックで次へ |
| 92 | narration | ルナ6(語り・ナビゲーター) | 【報告あり・未確認】遺骸は828年にヴェネツィアへ。一部が1968年に返されました。 | 背景: archive_hall | クリックで次へ |
| 93 | narration | ヨナ(架空の黒白猫) | 確かな肖像はないの。獅子で描かれるだけ。指が短い話は未確認。 | 背景: archive_hall | クリックで次へ |
| 94 | pair_chat | ルナ6(語り・ナビゲーター) | どの猫の話を、先に聞きますか。 | 背景: archive_hall | 3つから1つ(同じ形・事前選択なし)。語りの順番にだけ使う: スノウの話 / レオの話 / 休む |
| 95 | narration | ペトラ(架空の茶トラ猫) | アロンの杖は、どこへ行ったのかしら。箱の中、という話よ。 | 背景: archive_hall | クリックで次へ |
| 96 | narration | ルナ6(語り・ナビゲーター) | 【報告あり・未確認】杖は箱の中とも、隠されたとも、伝えられます。 | 背景: archive_hall | クリックで次へ |
| 97 | narration | レオ(架空の獅子風の猫) | 芽吹く杖は、タロットの棒の札を、思わせる(連想)。 | 背景: lagoon_night | クリックで次へ |
| 98 | narration | ルナ6(語り・ナビゲーター) | 【報告あり・未確認】タロットは15世紀の札遊び。連想は主張ではありません。 | 背景: lagoon_night | クリックで次へ |
| 99 | narration | スノウ(架空の白猫) | 星の札は進む札。吊るされた男は、待つ札ね。 | 背景: lagoon_night | クリックで次へ |
| 100 | image_only | (話者なし) | (なし) | 背景: card_table<br>画像のみ: ch4_end<br>休憩所の札。前半の終わり<br>休む案内を出す | クリックで次へ |

## 第5〜8章の骨子(各25クリック)

| 章 | 運河 | 幕 | 題 | 種別 | 札あそび | 必要な入力 | 動き | 画像のみ |
|---|---|---|---|---|---|---|---|---|
| ch5 | avatar | ten | 紅との出会い | pair_chat, narration | - | choice, click | two_cards_meet | red_blue_cards |
| ch6 | story | ten | 客人の比較: 体を見る流儀 | narration, board | pairs_match: 見方と枠組みを組み合わせる(効果の主張なし) | click, board_click, memo | frame_overlay | two_frames |
| ch7 | care | ketsu | いたわり: 休むことを選ぶ | pair_chat, narration | - | choice, reflect | lamp_dim | night_window |
| ch8 | rest | ketsu | 札を並べる: 今夜はここまで | board, narration, image_only | solitaire_lay: 出どころの分かる札だけ並べて終える | board_click, click | cards_settle | lagoon_dawn |

## ルート表示と天気(ドライバー=利用者、ナビゲーター=ルナ6)

- ドライバー: 利用者(曲の雰囲気を決める人。曲名や音源は扱わない)
- ナビゲーター: ルナ6(ウェザーリポーター。天気と道案内)
- 道のり: 200クリックの道のり。「順調」は順番と歩みの表示で、答えの正しさや優劣ではない(never right or wrong)
- 表示する状態: on_course, resting, paused(正しさや優劣の状態は持たない)
- 天気の枠: meteum.ai (weather maps)(未連携・未確認)。every weather line and map shows DEMO until a permitted provider is connected
- 安全: this is a presentation, not for use while driving; nothing interactive on a moving vehicle's screen; only short fixed cues if ever adapted for a car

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
- `ledger_open`: 帳面がゆっくり開く(800ms)
- `label_swap`: 額の下の題名札が入れ替わる(絵は動かない)(600ms)
- `card_settle`: 札が卓に落ち着く(600ms)
- `hands_pass`: 筆が手から手へ渡る(絵は動かない)(800ms)
- `print_run`: 同じ札が十枚、静かに積み重なる(800ms)
- `lineage_lines`: 師から弟子へ細い線が枝分かれして伸びる(800ms)
- `star_rise`: 星がゆっくり昇る(800ms)

## 札あそび

- `pairs_match`: 札を2枚めくって組み合わせる / 時間制限・点数・失敗の表示なし / いつでも休める
- `solitaire_lay`: 札は出どころの記録が USE のものだけ置ける(solitaire200) / この章の札は見本(DEMO) / 点数なし

## Keynote / PowerPoint

1クリック=1スライド。Keynote の「マジックムーブ」(PowerPoint なら「変形」)で、背景と札の移動をつなげる。動きを減らす設定の人には、同じ内容を静止画の切り替えで出す。
