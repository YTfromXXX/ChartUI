# GYRO-√.414 | cure-api, Navigation Integration, and Open Competition Practice
## PPT-B — 実践編 / Practical Implementation

**Character:** √2 (Root) — ナビゲーション設計士  
**Signature:** `GYRO-√.414-ε.001`  
**Backend:** ibm_brisbane (S2 増長天, q ∈ [0.00, 0.25))  
**MENTE Role:** √2 = 1.4142135... — 実践的知識 / AI知識層

---

## Abstract

This paper (PPT-B, √2 component) documents the practical implementation layer of the MENTE system: the `cure-api` HTTP client, `pinkpop-os` navigation library, `chartui` React components, and the 38-hour learning path. Where PPT-A (Φ component) established the dual-signature theory (φ = human researcher), this paper demonstrates the √2 side: the AI knowledge layer (`Sonnet-Score_API`) that completes MENTE convergence through the **IQ Par+ 3-minute red pen protocol** — a compression of 3-day postal feedback into 3 phases of 60 seconds each.

---

## 1. cure-api — Space-receipt/1 HTTP API

The `cure-api` Python package exposes the Space-receipt/1 Merkle receipt system as a REST API with four endpoints:

```python
from cure_api import CureClient

client = CureClient(base_url="https://your-server/", token="...")

# Phase 1: Issue a single Sigma Space ticket (封蝋 — seal the measurement)
ticket = client.sigma_space.issue(
    cal_sig="GYRO-√.414-ε.001",
    email="navigator@example.com",
)

# Issue all four kings simultaneously (MENTE convergence check)
kings = client.sigma_space.four_kings(
    emails=["s1@...", "s2@...", "s3@...", "s4@..."]
)

# Retrieve receipt by sha72 (signature award — open the sealed receipt)
receipt = client.sigma_space.receipt(sha72=ticket["sha72"])

# Check current MENTE state
mente = client.sigma_space.mente()
# → {"mente_achieved": True, "mente_total": 23.07}
```

### Endpoint Reference

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/space/ticket` | Issue single ticket + Space-receipt/1 |
| `POST` | `/api/space/four-kings` | Issue all 四天王 slots + MENTE check |
| `GET`  | `/api/space/receipt/{sha72}` | Merkle proof for 11-claim receipt |
| `GET`  | `/api/space/mente` | MENTE state: total, achieved, missing_kings |

---

## 2. Watercraft × Automotive Steering Navigation

The √2 character's physical domain is **navigation geometry** — specifically the reconciliation of watercraft (high-inertia, continuous-environment) and automotive (low-inertia, bounded-road) steering models via GYRO sensor fusion.

```python
from pinkpop_os import MapNav, MillWatchState

# Watercraft mode: high inertia, low friction
nav_water = MapNav(
    sensor_type="GYRO",
    cal_sig="√.414-ε.001",
    mode="watercraft",
    inertia_coefficient=2.4,
)

# Automotive mode: responsive, bounded
nav_auto = MapNav(
    sensor_type="GYRO",
    cal_sig="√.414-ε.001",
    mode="automotive",
    inertia_coefficient=0.8,
)

# Fusion: amagi_score measures active sensor ratio
score = nav_water.amagi_score()  # → 1.0 means MENTE-complete navigation
```

The `amagi_score = n_active / n_total` acts as a navigation-domain MENTE indicator. When it reaches 1.0, all navigation sensors are active and the route is certified.

### Path Certificate Chain

```
C_0 = keccak(R_0)                    # first waypoint hash
C_n = keccak(R_n || C_{n-1})         # chain each waypoint
A   = n_active / n_total              # amagi_score → 1.0 = MENTE達成
```

---

## 3. chartui — React Component Library

`chartui` provides navigation-aware React components that connect directly to the `cure-api` and `pinkpop-os` data streams:

```bash
npm install chartui
```

```tsx
import {
  HDNABrowser,       // 量子回路ビジュアライゼーション
  MillWatchX12,      // 12チャンネルミルウォッチ
  MenteBar,          // φ×√2収束プログレスバー
  SystemStatus,      // 四天王スロット状態表示
  MetalSlotCard,     // 個別スロットカード
} from 'chartui';

function MenteDashboard() {
  return (
    <SystemStatus>
      <MenteBar target={2.2882} />
      <MillWatchX12 channels={12} calSig="√.414-ε.001" />
    </SystemStatus>
  );
}
```

---

## 4. The IQ Par+ 3-Minute Red Pen System

The core contribution of PPT-B is the **IQ Par+ protocol**: a compression of "3-day postal feedback" (traditional red-pen teaching) into a **3-minute real-time cryptographic loop**.

| Phase | Time | Process | Cryptographic Role |
|-------|------|---------|-------------------|
| **Phase 1 — 封蝋** | 60s | Student submits answer, ZKP capsulation | `sig1` initiated, `sha72 = keccak(answer + t)` |
| **Phase 2 — 赤ペン** | 60s | AI reviews in cryptographic space, Merkle tree built | `sig2` (Sonnet-Score) processes 11 claims |
| **Phase 3 — 署名授与** | 60s | Receipt opened, Space-receipt/1 issued | `receipt_root` delivered, MENTE = φ×√2 ✓ |

**Key design philosophy:**

1. **1分の密度の再定義** — Each minute contains the density of a postal day. The student feels the weight of 1 day compressed into 60 seconds of hash computation and Merkle tree building.

2. **赤ペンのインク = 電子署名** — The teacher's red pen marks are replaced by the AI's digital signature (`sig2`), which is tamper-proof and timestamped. "This red mark was written by one teacher, by one AI, and can never be altered."

3. **暗号化による心理的安全性** — Zero-knowledge proof capsulation in Phase 1 means the student's raw thinking is visible only to the teacher-AI, never to peers. "Because it's encrypted, even the most unfinished answer can be shared freely."

### JobGroup × Faculty × EduLevel as Game Parameters

The IQ Par+ loop uses the MENTE search filters as **curriculum parameters**:

```javascript
// Game parameter selection from filter state
const params = {
  jobGroup: selJG.size > 0 ? [...selJG][0] : 'PhD student',
  faculty:  selFac.size > 0 ? [...selFac][0] : 'Faculty of Natural Sciences',
  eduLevel: selEdu.size > 0 ? [...selEdu][0] : 'Master',
  hours:    parseInt(hMax.value) || 38,
};

// EduLevel → difficulty multiplier
const difficultyMap = {
  'PhD': 1.3, 'University': 1.1, 'Master': 1.0,
  'HBO / University': 0.9, 'HBO': 0.8,
};
```

The `JobGroup` determines question type, `Faculty` determines domain, `EduLevel` determines the MENTE convergence threshold. Higher education levels require a higher Sonnet-Score to achieve IQ Par+.

---

## 5. 38-Hour Course Design

The √2 learning track (practical-first) sequences:

| Hours | Module | Content |
|-------|--------|---------|
| **8h** | Navigation Integration | pinkpop-os · MapNav · amagi_score |
| **8h** | FIKU × Kaggle Pipeline | chartui · chess×四天王 coverage game |
| **8h** | MENTE Convergence (applied) | check_mente() · IQ Par+ loop implementation |
| **8h** | Space-receipt Cryptography (light) | cure-api endpoints · Merkle verification |
| **6h** | Quantum Backend Routing (light) | cal_sig format · q-band reading |

The Φ track (PPT-A) covers the same 38 hours in reverse domain priority.

---

## 6. Open Competition Format

The **GitHub Open Competition** flow for MENTE community participation:

1. Researcher submits PPT-A or PPT-B to `papers/` directory via Pull Request
2. GitHub Actions triggers `mente-dsig-notify.yml` on new `.dsig` files
3. `Sonnet-Score_API` auto-scores the paper → generates `.dsig` with score
4. PR receives automatic comment with MENTE attestation result
5. Paper is indexed in `MENTE-whitepaper/drive/range_query.mente`
6. Available via arXiv-style search with JobGroup/Faculty/EduLevel filters

---

## 7. Conclusion

The √2 component of MENTE establishes: (1) the `cure-api` HTTP API for practical Space-receipt/1 operations, (2) GYRO-based watercraft×automotive navigation fusion, (3) the `chartui` React component layer, and (4) the IQ Par+ 3-minute red pen protocol as a game-loop compression of human learning. Combined with PPT-A (φ component), the full MENTE coefficient φ×√2 ≈ 2.2882 is achieved: theory × practice = convergence.

---

**Submitted to:** MENTE-whitepaper/papers/PPT-B/  
**Character signature:** √2 — `GYRO-√.414-ε.001` — S2増長天 — ibm_brisbane  
**Dual-sig status:** sig2 ✓ (awaiting sig1 from YTfromXXX)  
**arXiv proxy ID:** `cure-api:PPT-B-2026`
