# nurse_station 軽量版(ローカルで見ながらデザインする用)

GitHub の NurseStation から、**画面と、20問の道具と、それに必要なデータだけ**を取った軽量版です(約 250KB。テスト、配備用のひな型、Unity の仕様、ワーカーなどは入っていません)。鍵や個人情報は入っていません。

> 画面だけの版(`--frontend`)には、`prewriting.py` とデータ(`play/`、`deck/`、`docs/`)は入っていません。3 と 5 の節は、本体の軽量版で使ってください。
> **この複製は作業用のコピーです。本体は GitHub(`claude/nurse-station-departments`)で管理します。デザインの変更は、差分を本体のリポジトリへ戻してください。**

## 1. いちばん簡単: ダブルクリックで開く
`gui/console_single.html` を、ブラウザで開いてください(ダブルクリック、またはブラウザにドラッグ)。サーバーも、通信も要りません。どのブラウザでも開けます。

## 2. 見ながらデザインする(更新が、すぐ見える)
```bash
python3 gui/serve.py
```
`http://127.0.0.1:8300/` を開きます。`gui/style.css`、`gui/index.html`、`gui/console.js` を編集して、ブラウザを**再読み込み**すると反映されます(キャッシュしない設定です)。自分のパソコンの中(127.0.0.1)にだけ公開し、外からは見えません。止めるときは Ctrl+C。

編集のあと、1 ファイル版を作り直すには:
```bash
python3 gui/build_single.py
```

## 3. 執筆前の20問
```bash
python3 prewriting.py
```
5問ずつ出ます。Enter で飛ばし、`q` でいつでも止まります。答えは保存されません。メモを残すときだけ `python3 prewriting.py --out memo.md`(新しいファイルにだけ書きます)。

## 4. Tor や VPN のブラウザで見るとき
- この画面は、**外部へ通信しません**(読み込みも、送信も、ありません)。匿名化のための Tor や VPN は、**この画面を見るためには要りません**。
- 「Private Browser - TOR & VPN」のようなアプリが、`127.0.0.1` やファイルの表示を許すかは、**私は確認できていません**。見られない場合は、(1) の 1 ファイル版を開くか、(2) 別のブラウザで `http://127.0.0.1:8300/` を開いてください。
- Tor Browser は、ウィンドウの大きさを丸める設定があるので、画面の幅が、他のブラウザと少し違って見えることがあります(一般的な説明で、この環境では未確認)。
- 鍵、パスワード、メールアドレス、個人情報は、どの画面にも入力しないでください(この画面は、入力を保存も送信もしませんが、念のため)。

## 5. データを新しくするとき
`gui/demo_data.js` は、元のリポジトリで `python nurse_station/gui/build_demo.py` が JSON から作る生成物です。この軽量版では、**見た目(style.css、index.html、console.js)**の編集に使い、データを更新するときは、元のリポジトリから軽量版を作り直して(`python nurse_station/make_lite.py`)、上書きしてください。

## 6. GitHub から軽量に取る方法(あなたの端末で)
```bash
git clone --depth 1 --branch claude/nurse-station-departments --filter=blob:none --sparse https://github.com/SUPERGENESIS-xlv/ChartUI-G-s-_NurseStation.git nurse_station_lite_git
```
```bash
cd nurse_station_lite_git && git sparse-checkout set --no-cone '/nurse_station/gui/' '/nurse_station/play/' '/nurse_station/deck/' '/nurse_station/docs/research/' '/nurse_station/prewriting.py' && git checkout
```
必要な部分だけが、取得されます。
