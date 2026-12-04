# Sonnet-Browser × カーナビ構想 — タスクとスケジュール（2026-12）

本日の広告（IQ Par スコアカード / QPU Pop Pass）を、そのまま **入口・進行表・座席** として使う計画です。

## 0. 前提と線引き

| 項目 | 方針 |
|---|---|
| 舞台 | **自前のオープンワールド都市サンドボックス**（以下「シティ」）。GTA の名称・地図・車両・アイテム・ロゴ・画面は使わない。「GTA 空間」は社内の発想メモとしてのみ扱い、成果物には出さない |
| ランチャー結合 | Rockstar Games Launcher には公開された連携 API が無く、フックや改造は利用規約違反・BAN の対象になり得る。**`LauncherAdapter` という抽象境界だけを作り**、実装は自前ランチャー（`ppc_sdk launcher`）のみ。他社ランチャーとの結合は、ライセンスか公式 API が得られた時点で別タスクにする |
| アイテム「ノートブック」 | シティ内の **自前アイテム** として設計（経済イベントの記録帳）。Kaggle ノートブック（代用: `chartui/ple-key-check`）の出力を読み込む「リプレイ」画面と対になる |
| IBM | ロゴ・承認の示唆なし。公開値（qubit 数・稼働状態）のみ。実機データは Kaggle のスナップショットから |
| 秘密情報 | `PPC_PASS_SECRET` 等は環境変数／Kaggle Secrets。チャットやリポジトリに置かない |

## 1. 入口：Pop Pass ログイン（実装済み — `ppc_sdk/passlogin.py`）

```
広告 ──QR/リンク──▶ https://<game host>/play?t=<署名付きチケット>&src=<チャネル>&next=/path
  iqpar     IQ Par スコアカード   → 最初の画面: scorecard（ホール＝オンボーディング課題）
  poppass   Pop Pass 座席ボード    → seat_board（座席＝QPU、卓＝東南西北）
  campaign  量子キャンペーン/League → league
  kaggle    ノートブック出力       → notebook_replay（アイテム「ノートブック」の再生）
  launcher  CLI ランチャー         → chapter_select
```

- 座席・バックエンド・期限は **署名された中身だけ** から決まる。`src` とリファラは最初の画面を選ぶヒントにすぎない。
- 1 枚 1 回（nonce を消費）。退役座席は「メモリアル」＝閲覧のみ。
- `next` は同じゲーム内のパスだけ。外部 URL は `/` に戻す。

### 様々な URL からの介入シミュレーション（`python -m ppc_sdk pass-login simulate`）

| # | 入口 | 結果 | 理由 / 印 |
|---|---|---|---|
| 1 | IQ Par 広告 QR | 通過 | 東卓 A → scorecard |
| 2 | Pop Pass ボード | 通過 | 南卓 B → seat_board |
| 3 | キャンペーン（Artifact） | 通過 | 西卓 C → league |
| 4 | Kaggle ノートブック（代用 URL） | 通過 | 北卓 D → notebook_replay |
| 5 | 同じチケットをもう一度 | 拒否 | already used |
| 6 | チケット内の座席を書き換え | 拒否 | bad signature |
| 7 | 期限切れ | 拒否 | expired |
| 8 | そっくりドメイン | 拒否 | not a game host |
| 9 | 公開ホストで http | 拒否 | not a game host |
| 10 | `javascript:` URL | 拒否 | scheme refused |
| 11 | `next=https://evil…` | 通過 | ⚑ next を / に戻す |
| 12 | `next=//evil…` | 通過 | ⚑ next を / に戻す |
| 13 | `next=/round/1/seat` | 通過 | そのまま |
| 14 | src=campaign だがリファラは Kaggle | 通過 | ⚑ 不一致を記録（特典は付けない） |
| 15 | 他アカウントのノートブックから | 通過 | ⚑ foreign referrer |
| 16 | `game_qubits=999` を付加 | 通過 | ⚑ 無視（ゲーム値は URL から入らない） |
| 17 | チケット 2 枚 | 拒否 | repeated parameter |
| 18 | チケットなし | 拒否 | no ticket |
| 19 | 退役座席 | 通過 | view（閲覧のみ） |

テスト: `tests/backend/test_passlogin.py`（16 件）。

## 2. タスク（広告との対応つき）

| ID | タスク | 使う広告素材 | 成果物 | 完了条件 |
|---|---|---|---|---|
| T1 | Sonnet-Browser 骨組み：モノクロのロゴとテキストだけのアシスタント欄＋コメント欄 | ― | `desktop/sonnet/index.html` | 白黒 2 色・幅 360px でも崩れない |
| T2 | ブラウザに `/play` ログインを組み込む（チケット → 卓と最初の画面） | Pop Pass チケット | T1 に統合 | §1 の 19 ケースをブラウザ側でも再現 |
| T3 | IQ Par をオンボーディングに：ホール 1–4 ＝ 初回 4 課題、PAR＝目安手数 | IQ Par スコアカード | scorecard 画面 | ストローク記録が ppcinput/1 で往復する |
| T4 | アイテム「ノートブック」：シティ内の経済イベント（売買・移動・燃料）を記録し CSV/JSON 出力 | ― | `ppc_sdk/notebook_item.py` | Kaggle 出力と同じ形式でリプレイ可能 |
| T5 | カーナビ試作：区画＝4 卓（東南西北）、経路＝ホール、PAR＝想定所要、ストローク＝実際の区間数 | IQ Par＋4 卓 | 経路計画 CLI | 古典ソルバで経路を出し、ホール表示 |
| T6 | 経路最適化の「座席」：Pop Pass の座席ごとに解法を割当（既定は古典。QPU はスナップショットで稼働中の座席のみ） | Pop Pass 座席 | `qpu-check` 連携 | 稼働状態は Kaggle の `qpu.json` 由来のみ |
| T7 | `LauncherAdapter` 境界：起動・終了・セーブ受け渡しの最小インターフェースと、自前ランチャー実装 | ― | `ppc_sdk/launcher_adapter.py` | 他社ランチャー実装は空（ライセンス待ち）と明記 |
| T8 | ホワイトペーパー WP-02「チケットで入るカーナビ実験」：§1 の表と T5 の実測 | 全部 | `docs/whitepapers/WP-02_*` | 数値は実行ログ由来のみ |

## 3. スケジュール（案）

| 週 | 日程 | タスク | 並行して片付けるもの |
|---|---|---|---|
| W1 | 12/07–12/11 | T1, T2 | Kaggle：Secrets を付けて `ple-key-check` を Save Version → 出力確認 |
| W2 | 12/14–12/18 | T3, T4 | Model Garden 価格を `ple-harness/analysis/prices.json` へ（公式ページから） |
| W3 | 12/21–12/25 | T5, T6 | IBM スナップショットで座席照合・Pop Pass ボード再生成 |
| W4 | 12/28–01/08 | T7, T8 | PLE dev 実行（Docker が使える環境）→ 図 2・図 3 |

## 4. 未決事項
- 公開するゲームホスト名（今は `play.example.test` を仮置き。`PPC_GAME_HOSTS` で切替）
- カーナビの対象地域：実在都市の地図データを使うなら、ライセンスを確認する（OpenStreetMap なら ODbL の表示義務）
- 他社ランチャー連携：公式の連携手段があるかどうかを先方に問い合わせるかどうか

## 5. 進捗

### W1（12/04 着手）— T1・T2 完了
- 資料「Sonnet-Score-API and Sonnet-Browser IDEA」(4 ページ) から採用したもの：
  - 音価の格子：全・2分・4分・8分・16分 → 滞在時間の音価；
  - 反復・ダ・カーポ・セーニョ・コーダ → 移動の記号；
  - `‖: Text` 型のモノクロロゴ。
  - 参考シートやキャラクター画像、顔のシルエットは使わず、ロゴと音符は自前の図形で描画。
- `ppc_sdk/sonnetscore.py`（sonnetscore/1）：
  - セッションを楽譜にする。σ＝HMAC-SHA256（`SONNET_SIGMA_KEY`）。
  - クエリ（チケット）は記録しない。
- `desktop/sonnet/index.html`：
  - モノクロのブラウザ：アドレス欄、アシスタント（五線＋テキスト楽譜、気づき）、ページ別コメント欄。
  - `/play` のチケット事前チェック（署名と使用済みの判定はサーバー側）。
- `desktop/sonnet/entry_cases.data.js`：`pass-login simulate --js` で生成。
  ブラウザの事前チェックは Python の判定と 19/19 一致。
- テスト `tests/backend/test_sonnet.py`（6 件）：
  - JS と Python の楽譜が 40 セッションで一致；
  - ログイン後の楽譜にチケットが残らない；
  - 幅 360px で横スクロールなし。
- 未着手：
  - 「Google 検索結果の背後ふたつを学習」は W1 では扱っていない（検索結果のスクレイピングは行わない）。
    アシスタントの気づきは楽譜に基づく規則のみ。
