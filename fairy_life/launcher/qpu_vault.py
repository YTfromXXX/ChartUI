"""
QPU.PY — MENTE Coordinate Vault
仮想バックエンド: 座標位置(ハッシュ参照)のみを保護する機関

重要: 実際の認証情報(パスワード/トークン)は一切保存しない。
保存するのは「どのサービスに何が登録されているか」の座標参照のみ。
実際の復元はサービス側の正規手順が必要。
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Literal

VAULT_PATH = Path.home() / ".fairylife" / "qpu_vault.json"
VAULT_VERSION = "0.1.0"

ServiceType = Literal["oauth", "email", "phone", "api_key_ref", "wallet_ref", "custom"]


@dataclass
class ServiceCoord:
    """
    サービス座標 — 実値ではなくハッシュ参照のみ保存。
    account_ref: sha256(service_name + ":" + account_identifier)[:16]
    """
    service_name:  str
    service_type:  ServiceType
    endpoint_hint: str           # 例: "accounts.google.com"
    account_ref:   str           # sha256先頭16桁 (識別用, 復元不可)
    recovery_hint: str           # 例: "g***@gmail.com" (マスク済み)
    mente_tier:    str           # 登録時のMENTEティア
    registered_at: int           # unix timestamp
    qpu_session:   str = ""      # 登録時のQPU session ID (punch card ID)
    active:        bool = True


@dataclass
class VaultSnapshot:
    version:    str
    created_at: int
    coords:     list[ServiceCoord] = field(default_factory=list)
    punch_ids:  list[str]          = field(default_factory=list)  # 発行済みパンチカードID


class QPUVault:
    """座標保管庫 — MENTE閾値による書き込み保護付き"""

    WRITE_MENTE_MIN = 2.0   # 書き込みに必要な最低MENTE

    def __init__(self, vault_path: Path = VAULT_PATH) -> None:
        self._path = vault_path
        self._snap = self._load()

    def _load(self) -> VaultSnapshot:
        if self._path.exists():
            try:
                raw = json.loads(self._path.read_text())
                snap = VaultSnapshot(
                    version    = raw.get("version", VAULT_VERSION),
                    created_at = raw.get("created_at", int(time.time())),
                    punch_ids  = raw.get("punch_ids", []),
                )
                snap.coords = [ServiceCoord(**c) for c in raw.get("coords", [])]
                return snap
            except Exception:
                pass
        return VaultSnapshot(version=VAULT_VERSION, created_at=int(time.time()))

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "version":    self._snap.version,
            "created_at": self._snap.created_at,
            "coords":     [asdict(c) for c in self._snap.coords],
            "punch_ids":  self._snap.punch_ids,
        }
        self._path.write_text(json.dumps(data, ensure_ascii=False, indent=2))

    @staticmethod
    def _make_ref(service_name: str, account_id: str) -> str:
        """sha256(service:account)[:16] — 識別に使えるが元値に戻せない"""
        h = hashlib.sha256(f"{service_name}:{account_id}".encode()).hexdigest()
        return h[:16]

    @staticmethod
    def _mask(account_id: str) -> str:
        """最低限の表示用マスク: a***@b***.com"""
        if "@" in account_id:
            local, domain = account_id.split("@", 1)
            d_parts = domain.split(".")
            return f"{local[0]}***@{d_parts[0][0]}***.{'.'.join(d_parts[1:])}"
        if len(account_id) >= 4:
            return account_id[:2] + "***" + account_id[-2:]
        return "***"

    def register(
        self,
        service_name:  str,
        service_type:  ServiceType,
        endpoint_hint: str,
        account_id:    str,         # ← 実値は受け取るが保存しない
        recovery_hint: str | None,
        mente_score:   float,
        mente_tier:    str,
        qpu_session:   str = "",
    ) -> ServiceCoord:
        if mente_score < self.WRITE_MENTE_MIN:
            raise PermissionError(
                f"MENTE {mente_score:.4f} < {self.WRITE_MENTE_MIN} (要blossom以上)"
            )
        coord = ServiceCoord(
            service_name  = service_name,
            service_type  = service_type,
            endpoint_hint = endpoint_hint,
            account_ref   = self._make_ref(service_name, account_id),
            recovery_hint = recovery_hint or self._mask(account_id),
            mente_tier    = mente_tier,
            registered_at = int(time.time()),
            qpu_session   = qpu_session,
        )
        # 重複は上書き (同じ account_ref)
        self._snap.coords = [c for c in self._snap.coords if c.account_ref != coord.account_ref]
        self._snap.coords.append(coord)
        self._save()
        return coord

    def add_punch_id(self, punch_id: str) -> None:
        if punch_id not in self._snap.punch_ids:
            self._snap.punch_ids.append(punch_id)
            self._save()

    def list_coords(self) -> list[ServiceCoord]:
        return [c for c in self._snap.coords if c.active]

    def export_recovery_map(self) -> dict:
        """記憶喪失時用: マスク済み座標一覧 (実値なし)"""
        return {
            "vault_version": self._snap.version,
            "exported_at":   int(time.time()),
            "punch_cards":   len(self._snap.punch_ids),
            "services": [
                {
                    "service":       c.service_name,
                    "type":          c.service_type,
                    "endpoint":      c.endpoint_hint,
                    "account_hint":  c.recovery_hint,
                    "ref":           c.account_ref,
                    "tier_at_reg":   c.mente_tier,
                    "qpu_session":   c.qpu_session,
                }
                for c in self.list_coords()
            ],
        }


# ── デモ: 仮想サービス座標の登録 ─────────────────────────────────────────
if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from mente_session import calc_mente

    vault = QPUVault()

    # デモ用 MENTE (cure-bridge から取得するのが本番)
    mente = calc_mente(
        gta={"money": 2_000_000, "wanted": 0, "civ": "purple"},
        genshin={"resin": 35},
        bmi={"band": "GAMMA", "sig": "GAMMA-φ.618-ε.005"},
    )
    print(f"MENTE={mente['value']:.4f}  tier={mente['tier']}")

    # 仮想座標を登録 (実値はダミー文字列 — 本番では実際のアカウントIDを渡す)
    coords = [
        ("cure-api",   "api_key_ref", "localhost:8700",           "cure-api-key-local",       None),
        ("HoYoLAB",    "oauth",       "api-os.hoyolab.com",       "demo@hoyoverse.example",   "d***@h***.example"),
        ("FiveM",      "api_key_ref", "cfx.re/api",               "fivem-server-key-local",   "fivem-srv-***"),
        ("IBM Quantum","oauth",       "quantum.ibm.com",          "demo@ibm.example",         "d***@ibm.example"),
    ]

    for svc, stype, ep, aid, hint in coords:
        c = vault.register(
            service_name  = svc,
            service_type  = stype,
            endpoint_hint = ep,
            account_id    = aid,
            recovery_hint = hint,
            mente_score   = mente["value"],
            mente_tier    = mente["tier"],
            qpu_session   = "demo-ibm_marrakesh-0100110011111",
        )
        print(f"  ✓ {c.service_name:12s} ref={c.account_ref}  hint={c.recovery_hint}")

    print("\n── Recovery Map ──")
    rmap = vault.export_recovery_map()
    print(json.dumps(rmap, ensure_ascii=False, indent=2))
