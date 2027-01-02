#!/usr/bin/env python3
"""Machine-readable summary of docs/voting_design.md (DESIGN ONLY: no server and no tally code exists). The constants come from the play (deck/era_play.py) so the design and the ballot cannot drift apart; a test recomputes the worked example and compares the document with this record.
  python deck/voting_design.py   # writes play/voting_design.json"""
import importlib.util
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent


def _ep():
    sp = importlib.util.spec_from_file_location("era_play", HERE / "era_play.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


WEIGHTS = (3, 2, 1)
K_MIN = 20
MAX_BODY_BYTES = 1024
DEDUPE_RETENTION_DAYS_AFTER_PERIOD = 7
EXAMPLE = {"decade": "1990年代", "ballots": [(10, ["ロック", "ジャズ", "ポップス"]), (8, ["ポップス", "ロック", "クラシック"]), (7, ["ジャズ", "ポップス", "ロック"])],
           "scores": {"ロック": 53, "ポップス": 48, "ジャズ": 41, "クラシック": 8}, "voters": 25, "published_top3": ["ロック", "ポップス", "ジャズ"], "other_decade_voters": 12, "other_decade_published": False}


def build():
    ep = _ep()
    return {"format": "voting-design/1", "isProvisional": True, "document": "docs/voting_design.md",
            "status": "P1 implemented (deck/vote_tally.py and a loopback-only dev server, in memory, not deployed); production attestation, hosting, signing routine and legal review are NOT done; 20 voters and weekly are defaults until the owner decides",
            "ballot": {"id": "music_top3", "decades": ep.DECADES, "genres": ep.GENRES, "slots": 3, "cells": len(ep.DECADES) * len(ep.GENRES), "closed_choices_only": True},
            "manga": {"tallied": False, "reason": "free text would carry names of third-party works, spelling variants and possible personal data", "options_if_the_owner_wants_it": ["broad categories only", "an owner-prepared list checked with a legal professional"], "free_text_tally_recommended": False},
            "collected": ["ballot kind", "period (week)", "decade", "1 to 3 genres"],
            "not_collected": ["stored IP address", "device identifier", "account", "e-mail", "location", "advertising id", "free text", "time of vote inside the period"],
            "dedupe": {"one_vote_per_device_per_period": True, "token": "a one-way value made from the app-instance check result, different every period", "kept_until_days_after_period_end": DEDUPE_RETENTION_DAYS_AFTER_PERIOD, "raw_identifier_stored": False,
                       "limits": "reinstalling or changing device allows another vote; many fake devices cannot be stopped: results are a tendency, not statistics"},
            "scoring": {"method": "Borda", "weights": list(WEIGHTS), "minimum_voters_to_publish": K_MIN, "published": "rank order of the top 3 genres per decade, no scores, no counts (only '20 or more')", "tie_break": ["more first places", "order of the genre list"], "period": "week"},
            "worked_example": {"decade": EXAMPLE["decade"], "ballots": [{"voters": n, "ranking": r} for n, r in EXAMPLE["ballots"]], "scores": EXAMPLE["scores"], "voters": EXAMPLE["voters"], "published_top3": EXAMPLE["published_top3"], "other_decade_voters": EXAMPLE["other_decade_voters"], "other_decade_published": EXAMPLE["other_decade_published"]},
            "api": {"post": {"path": "/v1/ballots", "max_body_bytes": MAX_BODY_BYTES, "body_fields": ["ballot", "period", "decade", "genres"], "responses": [202, 400, 403, 409, 429], "current_week_only": True, "attestation": "sent in a header, verified, then discarded (not stored)"},
                    "get": {"path": "/v1/results/<period>.json", "signed": True, "sig": "a .sig.json beside it, made by the holder"}},
            "publication": {"static_signed_json": True, "host": "cure-api.com", "public_key_host": "sig2.online", "signer": "the holder (Claude never signs)", "app_verifies": "hash and Ed25519 signature before showing; nothing shown if it fails", "required_wording": "このアプリの投票者の結果です。世の中全体の人気ではありません。"},
            "options": {"A": "Cloudflare Workers with KV or D1 (recommended: small, no always-on server)", "B": "Google Cloud Run with Firestore (project sonnet-browser, trial credit)", "C": "AWS Lambda with DynamoDB (account not ready)"},
            "never": ["money, prizes, lotteries or points in exchange for votes", "identifying a person", "votes by children", "a claim of a public popularity ranking", "links to cryptocurrency, markets or prices"],
            "not_implemented_on_purpose": ["a production check that a request comes from a genuine app instance (the default verifier refuses everything)", "hosting and persistence (memory only)", "signing (the holder signs)", "a privacy policy and legal review"],
            "owner_decisions": ["whether to do it at all", "backend A, B or C", "minimum number of voters (20?)", "period (week?)", "who signs", "whether to tally manga at all (and how)", "a legal professional's review (privacy policy, App Store data declarations, prizes)"],
            "phases": [{"id": "P0", "what": "this design", "status": "done"}, {"id": "P1", "what": "tally code, a hosting-independent request handler and a loopback-only dev server (worked example pinned, random ballots checked against an independent calculation)", "status": "done (in memory, not deployed)"}, {"id": "P2", "what": "small private test with a few people (needs a host and a production attestation check first)", "status": "not started"}, {"id": "P3", "what": "public: privacy policy, review, signing routine", "status": "not started"}],
            "not_advice": "legal and privacy questions are not answered here; ask a legal professional"}


def main():
    (ROOT / "play/voting_design.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/voting_design.json")


if __name__ == "__main__":
    main()
