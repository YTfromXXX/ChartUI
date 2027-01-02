# AWS の次の一歩(かんたん版)

作成日: 2027-01-02。これは、**あなたの端末で、あなたが行う**手順です(私は AWS に接続できず、何も実行していません)。料金は報告された値で、**未確認**です。助言ではありません。

**ねらい**:lenia_OS の 2 依頼(検索語「花」と「蛇」)を、IQM Emerald で 1 回ずつ流して、結果を持ち帰る。**費用の目安は、2 依頼で約 0.92 ドル**。円にすると、1 ドル = 159.2 円(試用枠の表示からの推定)で**約 146 円**(150 円なら約 138 円)。1 依頼は、依頼料 0.30 ドル + 100 ショット × 0.0016 ドル = **0.46 ドル(約 73 円)**。

## 1. AWS のアカウント(まだなら)

- サインアップ、支払い方法、本人確認。**ルートユーザーに多要素認証**をつけて、ルートは日常に使わない。
- メールアドレス、鍵、口座番号は、**リポジトリにも、チャットにも、アプリにも書かない**。

## 2. 予算の警告と、装置の支出の上限(先に)

- 請求の画面で、**予算の警告**(例:3,000 円)。
- Braket の画面で、**装置ごとの支出の上限**。

## 3. 道具

```bash
pip install amazon-braket-sdk
aws configure sso
aws sso login
```

(シングルサインオン。鍵のファイルは作らない。)

## 4. まず、シミュレーターで 1 回(お金はかからない)

プロジェクトの `nurse_station` フォルダで:

```bash
mkdir -p ~/bcrn_out
python deck/braket_runner_template.py --card 1 --tag sim --out-dir ~/bcrn_out
```

`qcard12_01.sim.measured.json` ができれば OK。

## 5. 実機で、1 依頼ずつ(IQM Emerald)

Braket の画面で、**Emerald の ARN、今の料金、地域、利用できる時間帯**を確かめる。そして:

```bash
python deck/braket_runner_template.py --card 1 --tag flower --out-dir ~/bcrn_out --device-arn <Emerald の ARN> --per-shot-usd 0.0016 --shots 100 --max-usd 1 --i-accept-cost
python deck/braket_runner_template.py --card 1 --tag snake --out-dir ~/bcrn_out --device-arn <Emerald の ARN> --per-shot-usd 0.0016 --shots 100 --max-usd 1 --i-accept-cost
```

- `--max-usd 1`:見積もりが 1 ドルを超えるなら、**何も送らずに止まる**。
- `--tag`:**2 回目が 1 回目の結果を上書きしないための名前**(花と蛇は、同じカード 1 を使うので必須)。
- 同じ名前の結果が既にあると、**何も実行せずに止まる**(お金を使う前に確認する)。
- 料金の値(`0.0016`)は、画面に出ている値に**合わせる**。

## 6. 署名して、持ち帰る

```bash
python deck/sign_measured_file.py sign --key <あなたの Ed25519 の鍵> --file ~/bcrn_out/qcard12_01.flower.measured.json
```

署名するのは、**あなた**です(私は署名しません)。持ち帰るのは、結果のファイル 2 つの中の、`counts`(回数)と `duration_seconds`(所要時間)。

## 7. うまくいかないとき

| 出たこと | すること |
|---|---|
| `already exists` | `--tag` を変える(上書きしない決まり) |
| 装置が使えない・待ちが長い | 別の時間にする。**0.03 秒は設定できない**ので、所要時間を記録するだけ |
| `above --max-usd` | 料金の値と、ショット数を見直す(何も送られていない) |
| 迷ったら | そこで止めてよい。急がない |
