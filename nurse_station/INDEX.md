# nurse_station: 案内図 (INDEX)

フォルダは移動していません(テストや書き出しスクリプトがパスに依存するため)。どこに何があるかを、ここで案内します。ここに書いたパスは、テストが「実在するか」を確かめます。

## 読む順番
1. `README.md`: 全体の説明
2. `docs/paper_stage_framework.md`: 論文ステージ(起承転結・背景・主張の確認状況)
3. `deck/storyboard.md`: **200クリックのデッキの台本と脚本**(第1章 碧の語り、第2章 出どころを問う、第3章 工房の分業、第4章 札遊び、第5章 紅との出会い、第6章 客人の比較)
4. `docs/research_notes_and_discussion.md`: 調査メモ(名前と出典の状況)、ルート表示と天気、議論の材料
5. `solitaire200/HANDOFF.md`: Mac や次の作業場所への引き継ぎ

## 物語・台本・デッキ
- `play/fairy_play.json`: 妖精の旅の戯曲(チャンネル14)
- `play/paper_stage.json`: 論文ステージ(4幕・背景・要確認の主張・選択場面・メモ欄)
- `play/gem_backstory.json`: 紅と碧の生い立ち(架空)と、語りの借用枠(空)
- `play/venice_scenes.json`: ヴェネツィアに置き換えた2つの場面と、架空のペルソナ、層の決定案
- `deck/venice_scenes.py`: その検査
- `play/insertion_plan.json`: ベッリーニ・岡青洲・映画館の雰囲気を、どの章に入れるか(同意の場面つき)
- `deck/insertion_plan.py`: その検査
- `play/cyber_venice_world.json`: サイバー・ヴェネチアの世界観(連想を形として、ギルガメッシュの骨格、宅録選手)
- `deck/cyber_world.py`: その検査
- `play/travel_log.json`: 400光年の航海日誌(暦を天気の計器に)
- `deck/travel_log.py`: その検査
- `calendar_weather.py`: 暦の換算(ユリウス・コプト・イスラム表計算)と、デモの天気の一行
- `play/cat_household.json`: 第4章の修道士と四匹の猫(スノウ、レオ、ペトラ、ヨナ)と、タロットの連想
- `play/gem_red_kit.json`: gemRed の持ち物と知識シート(未連携・未確認)
- `play/purple_back_monitor.json` と `.html`: gemPurple の背中を、描画研究のモニター(窓)にする設計と試作(点滅なし、永遠に循環、とめられる)。生成と検査は `deck/purple_monitor.py`
- `unity/PurpleMonitor/`: C# のドライバーの雛形と NUnit テスト(生成、Unity では未実行)。生成は `deck/purple_driver.py`
- `play/purple_unity_spec.json` と `docs/purple_unity_spec.md`: 背中モニターの Unity 用の描画仕様(仕様のみ、数字は仮)。基準の関数と検査は `deck/purple_unity.py`
- `play/gem_purple_profile.json`: gemPurple(紫)の架空のプロフィールと、好きな映画・漫画(題名だけ)。検査は `deck/purple_profile.py`
- `play/red_istanbul_drama.json`: 戯曲「木々の揺れる丘」(創作、四幕)。検査は `deck/drama.py`
- `play/red_shop_lab.json` と `.html`: 紅の店の内装、紅のウィッグ、美容カリキュラム(20時間・仮)、ペルソナ型の検索(呼び名は札だけ)。生成と検査と基準のパーサーは `deck/red_shop_lab.py`
- `play/instructor_profiles.json` と `play/profile_shop_ui.html`: 講師プロフィール(架空の6人)と、ショップ風のフロント UI(実在の方の紹介文は形式の参考だけ)。生成と検査は `deck/profile_ui.py`
- `play/sonnet_ios_plan.json`: Sonnet Browser の iOS アプリの設計(設計のみ。講座、役割と2段階の確認、配布の条件)。検査は `deck/sonnet_ios_plan.py`
- `play/card_ballots.json`: メモリーカード S1 と C1 の、項目3つの投票用紙(検査 `deck/card_ballots.py`)
- `play/wig_exam.json`、`docs/wig_exam.md`: 紅の Updoll 美容師テスト(架空のシミュレーション。12位の計算つき)。計算と検査は `deck/wig_exam.py`
- `play/purple_polls.json` と `.html`: 紫のソフトストアの投票(成人の自己申告の年代、選ぶだけ、保存しない)。生成と検査は `deck/purple_polls.py`
- `play/music_personas.json` と `.html`: 音楽ペルソナと衣装(5つの楽器、LLM の入口との遊びの割り当て)。生成と検査は `deck/music_personas.py`
- `play/botanical_menu.json` と `.html`: ボタニカルショップの総合メニュー(紅=AIウィッグ、紫=古典のデータセット。メモリーカード風の札を、空の「登録前」でリスト)。生成と検査は `deck/botanical_menu.py`
- `play/botanical_shop.json` と `.html`: 紫と紅のボタニカルショップの窓(デモ。背景の木と花瓶と花。購入はポイントのデモで、出金不可)。生成と検査は `deck/botanical_shop.py`
- `play/narrator_positions.json`: 碧のナレーションの年齢設定と、風刺画を解説するファブリカの視点(架空の成人のみ。嫉妬は年齢の差から、名前を呼ぶだけ)。検査は `deck/narrator_positions.py`
- `play/ch7_api_plan.json`: 第7章の25クリックに、25個の API と LLM の想定を割り当てた計画(何も呼ばない、鍵なし)。検査は `deck/ch7_plan.py`
- `play/market_tables.json`: 成人向けゲーム、配信の経路、出会い系アプリ、メルカリと NFT の市場の表(すべて仮・未検証)。検査は `deck/market_tables.py`
- `play/gem_branches.json`: 5体の gem の学習ブランチを、1つの幹(台帳と表)に統合した記録
- `play/cs2_tables.json`: CS2 の市場調べと、5色の gem の遊び方、武器と入力機器の表(すべて仮・未検証)。検査は `deck/cs2_tables.py`
- `play/mail_exchange.json`: gemBlue と gemRed のメールの下書きと規則(送信しない、アドレスは空欄、催促の回数は末尾・上限3回)
- `play/aim_scene.json`: 15秒の的当て練習シーンの案(丸い的だけ)。検査は `deck/mail_plan.py`
- `play/fabrica_plan.json`: ファブリカの設計書(仮)。4つの層、3体のgem、メールの空欄、数字はすべて仮。検査は `deck/fabrica_plan.py`
- `play/nurse_supergenesis.json`: 作中のナース SUPERGENESIS-xlv(架空の看護師長)
- `play/ch7_prewriting.json`: 第7章の執筆前の20問(5問ずつ4回)
- `prewriting.py`: その問診の道具とメモ(`python nurse_station/prewriting.py`。答えは保存しない)
- `play/cinema_plan.json`: 映画(と小説)の計画。題名と注意書きだけ
- `play/gem_red_education.json`: gemRed の学びの計画(ナースステーションの方法、中国の旅は計画のみ)
- `play/red_istanbul_walk.json`: 赤いイスタンブールの自由な散歩(ジェラシーを、名前を呼んで置く)
- `deck/red_walk.py`: それらの検査と、散歩の歩行
- `play/gem_red_animation.json`: 灰の層の長いアニメーション台本(紅のプロフィール、37カット、九体のミューズの操り人形)
- `deck/animation_script.py`: その検査と絵コンテ(`deck/gem_red_animation.md`)の生成
- `deck/muse_staff.py`: 五線に吊られる九体の人形の絵(`play/muse_staff.svg`)
- `play/gem_red_theory.json`: gemRed の理論の知識シート(蛇0・木1、ドゥルーズ=ガタリの語彙は比喩、医学史は歴史だけ)
- `spin_strip.py`: 台帳を蛇(0)と木(1)の地層にする(検証済みだけが木)
- `spin_geometry.py`: 花(黄金角)と髪(編み)の幾何学
- `play/spin_flower_hair.svg`: その絵(コードで描いたもの)
- `play/istanbul_scenes.json`: イスタンブールの2つの場面(細密画の工房、灰の層)
- `deck/istanbul_scenes.py`: その検査
- `play/lounge_trip.json`: ルナ6のラウンジ話(音楽API・旅行の枠は設計のみ)
- `deck/deck_plan.json`: 200クリックのデッキ計画(1クリック=1スライド)
- `deck/deck_plan.py`: 計画の検査と `deck/storyboard.md` の生成
- `solitaire200/spec.json`: 200枚の札の配置(空)と、英語タイトル
- `solitaire200/logo.svg`: 英語ロゴ

## 画面(コンソール)
- `gui/index.html`: コンソール本体(`python -m http.server --bind 127.0.0.1 -d nurse_station/gui 8300`)
- `gui/console_model.js`: 画面の純粋なモデルと検証
- `gui/console_single.html`: **生成物**。画面を1ファイルにしたもの(ダブルクリックで開く。`gui/build_single.py` が作る)
- `gui/serve.py`: 見ながらデザインする用の、自分のパソコンの中だけのサーバー
- `make_lite.py`: 軽量版(画面と20問の道具とデータ、約100KB)を作る。説明は `docs/lite_readme.md`
- `gui/demo_data.js`: **生成物**(`gui/build_demo.py` が JSON から作る。手で編集しない)

## 調査と出どころ
- `docs/research/venetian_solitaire_ledger.json`: 史実の台帳(主張93・検証済み 0)
- `docs/research_notes_and_discussion.md`: 調査メモと議論
- `provenance_record.py`: 出どころの関門(由来不明は隔離)

## 安全・部署・メール
- `care_safety.py`: ケア部署の安全な振り分け
- `departments.example.json`: 部署と看護師
- `persona_mail.py`: ペルソナのメールの別名(自分のドメインだけ)
- `command_layer.py`: 緊急時の確認レイヤー(実行はしない)
- `llm_taxonomy.json`: モデルの8クラス(ルナ6に見せる範囲)

## 配備・検証
- `deploy/vultr`: systemd とリバースプロキシのひな型
- `worker`: メール受け口(中身を見ない)
- `unity/humanoid_spec.json`: ヒューマノイドの動き・表情の仕様
- `tests`: テスト一式
- `github/nurse_station.yml`: CI(書き出し時に `.github/workflows` へ入る)

## 生成物と手書きの区別
- 生成物: `gui/demo_data.js`、`deck/storyboard.md`。元の JSON を直してから、`python nurse_station/gui/build_demo.py` と `python nurse_station/deck/deck_plan.py` を実行する。
- 手書き: 上記の JSON と文書。
