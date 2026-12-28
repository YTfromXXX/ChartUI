"""MothBlast バッチ画像処理パイプライン.

witch_craft(draft) フォルダーの大アルカナ鉛筆スケッチ画像を受け取り:
  1. ファイル名 → アルカナID マッピング
  2. 各カードのゲームデータ付与 (新シンボル / レベル / T-shot座標)
  3. ルナシーフィルター (PS-Flt A/B) パラメーター添付
  4. output/ にJSONサマリーを書き出し

使用方法:
  python batch_process.py --src /path/to/witch_craft --route tarot
  python batch_process.py --src /path/to/witch_craft --route chess
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# 相対インポート対応
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mothblast.card_processor.arcana_game import (
    ARCANA_GAME_DATA,
    build_card_data,
    build_all_cards,
    run_survival_ranking,
)
from mothblast.card_processor.filter_ab import apply_filter_ab

# ──────────────────────────────────────────────────────────────
# ファイル名 → アルカナID マッピング
# ──────────────────────────────────────────────────────────────
FILENAME_MAP: dict[str, int] = {
    "the_fool":          0,
    "the_magician":      1,
    "the_highpriestess": 2,
    "the_empress":       3,
    "the_emperor":       4,
    "the_hierophant":    5,
    "the_lovers":        6,
    "the_chariot":       7,
    "strength":          8,
    "the_strength":      8,
    "the_hermit":        9,
    "wheel_of_fortune":  10,
    "the_wheel":         10,
    "justice":           11,
    "the_justice":       11,
    "the_hanged_man":    12,
    "death":             13,
    "the_death":         13,
    "temperance":        14,
    "the_devil":         15,
    "the_tower":         16,
    "the_star":          17,
    "the_stars":         17,
    "the_moon":          18,
    "the_sun":           19,
    "judgement":         20,
    "the_judgement":     20,
    "the_world":         21,
}

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def resolve_arcana_id(path: Path) -> int | None:
    """ファイル名からアルカナIDを解決。マッチしない場合はNone。"""
    stem = path.stem.lower()
    # 先頭のアンダースコア・数字・ドットを除去
    clean = stem.lstrip("_.-0123456789")
    # 末尾の余分文字を除去
    for suffix in ("-mask", " copy", "_copy", "(1)", "(2)"):
        clean = clean.replace(suffix, "")
    clean = clean.strip("_. ")

    # 完全一致
    if clean in FILENAME_MAP:
        return FILENAME_MAP[clean]

    # 部分一致
    for key, arcana_id in FILENAME_MAP.items():
        if key in clean or clean in key:
            return arcana_id

    return None


def scan_source_dir(src_dir: Path) -> list[dict[str, Any]]:
    """ソースディレクトリをスキャンして画像ファイルリストを生成。"""
    from typing import Any
    files: list[dict[str, Any]] = []
    if not src_dir.exists():
        return files

    for f in sorted(src_dir.iterdir()):
        if f.suffix.lower() not in SUPPORTED_EXTS:
            continue
        arcana_id = resolve_arcana_id(f)
        files.append({
            "path": str(f),
            "filename": f.name,
            "arcana_id": arcana_id,
            "resolved": arcana_id is not None,
        })
    return files


def process_batch(src_dir: Path, route: str = "tarot", output_dir: Path | None = None) -> dict:
    """バッチ処理メイン関数。"""
    from typing import Any
    output_dir = output_dir or (Path(__file__).parent.parent / "output")
    output_dir.mkdir(parents=True, exist_ok=True)

    # ファイルスキャン
    files = scan_source_dir(src_dir)
    resolved = [f for f in files if f["resolved"]]
    unresolved = [f for f in files if not f["resolved"]]

    print(f"[scan] {len(files)} files found | resolved: {len(resolved)} | unresolved: {len(unresolved)}")
    if unresolved:
        print(f"[warn] unresolved files: {[f['filename'] for f in unresolved]}")

    # 各カードのゲームデータ生成
    card_results: list[dict] = []
    for entry in resolved:
        arcana_id = entry["arcana_id"]
        card = build_card_data(arcana_id, route)
        # Filter A/B 適用
        filter_result = apply_filter_ab(card)
        card["filter_ab_result"] = filter_result
        card["source_file"] = entry["filename"]
        card_results.append(card)

    # 未スキャンのカードも基本データで補完
    resolved_ids = {c["arcana_id"] for c in card_results}
    for arcana_id in range(22):
        if arcana_id not in resolved_ids:
            card = build_card_data(arcana_id, route)
            card["filter_ab_result"] = apply_filter_ab(card)
            card["source_file"] = None  # Macからのファイル待ち
            card_results.append(card)

    card_results.sort(key=lambda c: c["arcana_id"])

    # Survival Rankingサンプル実行
    survival = run_survival_ranking([0, 18])  # 初回デフォルト: Fool + Moon

    summary = {
        "route": route,
        "source_dir": str(src_dir),
        "files_scanned": len(files),
        "files_resolved": len(resolved),
        "files_unresolved": len(unresolved),
        "unresolved_names": [f["filename"] for f in unresolved],
        "cards": card_results,
        "survival_ranking_sample": survival,
    }

    # JSON出力
    out_file = output_dir / f"arcana_batch_{route}.json"
    with open(out_file, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    print(f"[output] {out_file}")

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="MothBlast arcana batch processor")
    parser.add_argument("--src",   type=Path, required=False,
                        default=Path("/tmp/witch_craft"),
                        help="witch_craft(draft)フォルダーのパス")
    parser.add_argument("--route", choices=["tarot", "chess"], default="tarot")
    parser.add_argument("--out",   type=Path, default=None)
    args = parser.parse_args()

    if not args.src.exists():
        print(f"[warn] src dir not found: {args.src}")
        print("[info] ファイルなしでゲームデータのみ生成します")
        args.src.mkdir(parents=True, exist_ok=True)

    result = process_batch(args.src, args.route, args.out)
    print(f"[done] {len(result['cards'])} cards processed for route={result['route']}")


if __name__ == "__main__":
    main()
