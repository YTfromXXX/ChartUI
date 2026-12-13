"""
FIKU Identity — Fairy delegate manifest.

Each FIKU instance holds:
  - A QPU punch-card fingerprint (card_id + bitstring hash) as its soul-mark
  - A list of service coordinate refs (sha256[:16] only — never actual keys/emails)
  - A MENTE tier that gates what services it may access

Actual credentials live only in the user's real auth managers.
This file stores WHERE things are registered, not WHAT they are.
"""
import hashlib, json, time
from pathlib import Path
from typing import Optional

FIKU_STORE = Path(__file__).parent / "data" / "fiku_identities.json"

TIER_SERVICE_GATES = {
    "sprout":   ["mothblast-public"],
    "blossom":  ["mothblast-public", "github-email", "github-ssh", "hoyolab"],
    "bloom":    ["mothblast-public", "github-email", "github-ssh", "hoyolab",
                 "ibm-quantum", "fivem-rcon", "cure-api-admin"],
}


def _load() -> dict:
    FIKU_STORE.parent.mkdir(parents=True, exist_ok=True)
    if FIKU_STORE.exists():
        return json.loads(FIKU_STORE.read_text())
    return {}


def _save(data: dict):
    FIKU_STORE.write_text(json.dumps(data, indent=2, ensure_ascii=False))


def soul_mark(card_id: str, bitstring: str) -> str:
    """Derive a 16-char soul mark from punch card — deterministic, non-reversible."""
    raw = f"fiku:{card_id}:{bitstring}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def register_fiku(
    fiku_id: str,          # e.g. "FIKU-0"
    card_id: str,
    bitstring: str,
    mente_tier: str,       # sprout / blossom / bloom
    display_name: str = "フェアリー",
) -> dict:
    """Create or update a FIKU identity record."""
    data = _load()
    mark = soul_mark(card_id, bitstring)
    entry = data.get(fiku_id, {})
    entry.update({
        "fiku_id":      fiku_id,
        "display_name": display_name,
        "soul_mark":    mark,
        "mente_tier":   mente_tier,
        "card_id":      card_id,
        "bitstring":    bitstring,
        "created_at":   entry.get("created_at", int(time.time())),
        "updated_at":   int(time.time()),
        "delegates":    entry.get("delegates", {}),
    })
    data[fiku_id] = entry
    _save(data)
    return entry


def grant_service(
    fiku_id: str,
    service_name: str,     # e.g. "github-ssh"
    vault_ref: str,        # sha256[:16] from QPUVault
    hint: str,             # masked hint e.g. "ssh-ed25519 AAAA..."
    mente_tier: str,
) -> dict:
    """
    Grant FIKU access to a service coordinate reference.
    Does NOT store the actual key/email — only the vault ref + hint.
    """
    allowed = TIER_SERVICE_GATES.get(mente_tier, [])
    if service_name not in allowed:
        raise PermissionError(
            f"MENTE tier '{mente_tier}' cannot delegate '{service_name}'. "
            f"Allowed: {allowed}"
        )
    data = _load()
    if fiku_id not in data:
        raise KeyError(f"FIKU '{fiku_id}' not registered. Call register_fiku first.")
    data[fiku_id]["delegates"][service_name] = {
        "vault_ref":  vault_ref,
        "hint":       hint,
        "granted_at": int(time.time()),
    }
    _save(data)
    return data[fiku_id]["delegates"][service_name]


def revoke_service(fiku_id: str, service_name: str):
    data = _load()
    if fiku_id in data:
        data[fiku_id]["delegates"].pop(service_name, None)
        _save(data)


def get_identity(fiku_id: str) -> Optional[dict]:
    return _load().get(fiku_id)


def list_delegates(fiku_id: str) -> dict:
    """Return delegate map (refs + hints only, never actual values)."""
    entry = get_identity(fiku_id)
    return entry["delegates"] if entry else {}


def export_identity_card(fiku_id: str) -> dict:
    """
    Safe export for display in CarNav / UI.
    Shows soul mark, tier, service list — no actual credential values.
    """
    entry = get_identity(fiku_id)
    if not entry:
        return {}
    return {
        "fiku_id":      entry["fiku_id"],
        "display_name": entry["display_name"],
        "soul_mark":    entry["soul_mark"],
        "mente_tier":   entry["mente_tier"],
        "services":     list(entry["delegates"].keys()),
        "delegate_count": len(entry["delegates"]),
    }


if __name__ == "__main__":
    # Demo: register FIKU-0 from ibm_marrakesh punch card
    from qpu_vault import QPUVault

    vault = QPUVault()
    vault.register(
        service_name="github-ssh",
        service_type="git-hosting",
        endpoint_hint="github.com:22",
        account_id="metadogg00@gmail.com",  # used to compute ref, NOT stored
        recovery_hint="github account: m***00",
        mente_score=2.49,
        mente_tier="blossom",
        qpu_session="ibm_marrakesh_0100110011111",
    )
    vault.register(
        service_name="github-email",
        service_type="email-identity",
        endpoint_hint="github.com notifications",
        account_id="metadogg00@gmail.com",
        recovery_hint="g***@gmail.com",
        mente_score=2.49,
        mente_tier="blossom",
        qpu_session="ibm_marrakesh_0100110011111",
    )

    coords = {c.service_name: c.__dict__ for c in vault.list_coords()}
    ssh_ref  = coords["github-ssh"]["account_ref"]
    mail_ref = coords["github-email"]["account_ref"]

    fiku = register_fiku(
        fiku_id="FIKU-0",
        card_id="72c9af8ec0b3",
        bitstring="0100110011111",
        mente_tier="blossom",
        display_name="スハル",
    )
    print(f"FIKU-0 soul_mark: {fiku['soul_mark']}")

    grant_service("FIKU-0", "github-ssh",   ssh_ref,  "ssh-ed25519 AAAA...", "blossom")
    grant_service("FIKU-0", "github-email", mail_ref, "g***@gmail.com",      "blossom")

    card = export_identity_card("FIKU-0")
    print(json.dumps(card, indent=2, ensure_ascii=False))
