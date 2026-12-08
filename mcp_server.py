"""
mcp_server.py - Milestone 4 | ClaimWise AI (PT Asuransi Kesehatan Inhealth)

Server alat bisnis berbasis FastMCP (Model Context Protocol).
Alat terhubung ke database operasional SQLite (data/claimwise.db) dan memakai
graf triase klaim dari Milestone 1 serta aturan alokasi verifikator dari Milestone 2.

Alat yang diekspos:
  1. check_policy_status       - status polis, masa tunggu, sisa plafon
  2. get_claim_status          - status klaim + pemantauan SLA 14 hari kerja
  3. find_eligible_verifiers   - verifikator yang memenuhi hard constraint M2
  4. calculate_claim_route     - rute triase biaya minimum (UCS / A*) dari M1

Prinsip keamanan:
  - Semua query SQL berparameter (anti SQL-injection) dan koneksi READ-ONLY.
  - Argumen divalidasi ketat lewat JSON Schema (pattern, batas nilai, enum).
  - Setiap kegagalan dikembalikan sebagai ToolError dengan pesan yang
    menjelaskan cara memperbaiki argumen (mendukung self-correction agen).

Menjalankan sebagai server stdio :  python mcp_server.py
Inisialisasi / reset database    :  python mcp_server.py --init-db
"""
import heapq
import os
import re
import sqlite3
import sys
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from typing import Annotated, Literal, Optional

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("CLAIMWISE_DB", BASE_DIR / "data" / "claimwise.db")).resolve()

SLA_LIMIT_BUSINESS_DAYS = 14        # batas SLA (Milestone 1, Bab 1.2)
FRAUD_RISK_THRESHOLD = 0.65         # batas risiko tinggi (Milestone 2, Bab 1.5)
LOW_RISK_THRESHOLD = 0.35           # ASUMSI tim - samakan dengan dokumen 03 (kebijakan penilaian risiko)

POLICY_ID_PATTERN = r"^POL-\d{4}$"
CLAIM_ID_PATTERN = r"^CLM-\d{5}$"

# --------------------------------------------------------------------------- #
# 1. DATABASE (seed data ilustratif - bukan data resmi Inhealth)
# --------------------------------------------------------------------------- #
SCHEMA = """
CREATE TABLE IF NOT EXISTS policies (
    policy_id TEXT PRIMARY KEY, holder_name TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('ACTIVE','EXPIRED','SUSPENDED')),
    start_date TEXT NOT NULL, waiting_period_days INTEGER NOT NULL,
    plafon_idr INTEGER NOT NULL, used_idr INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY, policy_id TEXT NOT NULL REFERENCES policies(policy_id),
    claim_type TEXT NOT NULL CHECK (claim_type IN ('OUTPATIENT','INPATIENT','SURGICAL','FRAUD_SUSPECT')),
    amount_idr INTEGER NOT NULL, hospital_id TEXT NOT NULL, diagnosis_icd10 TEXT,
    checkpoint TEXT NOT NULL, risk_score REAL NOT NULL, complexity INTEGER NOT NULL,
    submitted_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS verifiers (
    verifier_id TEXT PRIMARY KEY, name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('JUNIOR','SENIOR','MEDICAL_ADVISOR','FRAUD_INVESTIGATOR')),
    max_claim_amount_idr INTEGER NOT NULL, affiliated_hospitals TEXT NOT NULL DEFAULT '',
    max_daily_workload INTEGER NOT NULL DEFAULT 20, max_daily_claims INTEGER NOT NULL DEFAULT 12,
    current_workload INTEGER NOT NULL DEFAULT 0, current_claims INTEGER NOT NULL DEFAULT 0
);
"""


def _days_ago(n: int) -> str:
    return (date.today() - timedelta(days=n)).isoformat()


def _seed_rows():
    policies = [
        ("POL-1001", "Budi Santoso", "ACTIVE", _days_ago(400), 30, 50_000_000, 12_500_000),
        ("POL-1002", "Siti Aminah", "ACTIVE", _days_ago(20), 30, 30_000_000, 0),
        ("POL-1003", "Agus Pratama", "EXPIRED", _days_ago(800), 30, 40_000_000, 5_000_000),
        ("POL-1004", "Maria Lestari", "ACTIVE", _days_ago(500), 30, 100_000_000, 95_000_000),
        ("POL-1005", "Hendra Wijaya", "SUSPENDED", _days_ago(300), 30, 60_000_000, 1_000_000),
    ]
    claims = [
        ("CLM-00001", "POL-1001", "OUTPATIENT", 1_500_000, "RS-001", "J06.9", "FastTrack", 0.12, 1, _days_ago(3)),
        ("CLM-00002", "POL-1002", "INPATIENT", 18_000_000, "RS-002", "A09", "PolicyValidation", 0.40, 3, _days_ago(5)),
        ("CLM-00003", "POL-1001", "SURGICAL", 45_000_000, "RS-003", "K35.8", "MedicalReview", 0.55, 5, _days_ago(24)),
        ("CLM-00004", "POL-1004", "FRAUD_SUSPECT", 22_000_000, "RS-004", "S72.0", "FraudInvestigation", 0.82, 4, _days_ago(9)),
        ("CLM-00005", "POL-1003", "OUTPATIENT", 900_000, "RS-001", "K29.7", "Rejected", 0.20, 1, _days_ago(30)),
        ("CLM-00006", "POL-1004", "INPATIENT", 12_000_000, "RS-003", "I10", "StandardReview", 0.45, 3, _days_ago(2)),
    ]
    verifiers = [
        ("V-01", "Rina Junior", "JUNIOR", 25_000_000, "", 20, 12, 4, 3),
        ("V-02", "Dodi Senior", "SENIOR", 25_000_000, "", 20, 12, 10, 6),
        ("V-03", "dr. Hendra (Medical Advisor)", "MEDICAL_ADVISOR", 100_000_000, "", 20, 12, 8, 4),
        ("V-04", "Fajar (Fraud Investigator)", "FRAUD_INVESTIGATOR", 250_000_000, "", 20, 12, 5, 2),
        ("V-05", "Laras Senior", "SENIOR", 25_000_000, "RS-003", 20, 12, 18, 11),
    ]
    return policies, claims, verifiers


def init_db(path: Path = DB_PATH, force: bool = False) -> Path:
    """Membuat database + data seed. force=True menghapus database lama."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if force and path.exists():
        path.unlink()
    with closing(sqlite3.connect(path)) as con:
        con.executescript(SCHEMA)
        if con.execute("SELECT COUNT(*) FROM policies").fetchone()[0] == 0:
            policies, claims, verifiers = _seed_rows()
            con.executemany("INSERT INTO policies VALUES (?,?,?,?,?,?,?)", policies)
            con.executemany("INSERT INTO claims VALUES (?,?,?,?,?,?,?,?,?,?)", claims)
            con.executemany("INSERT INTO verifiers VALUES (?,?,?,?,?,?,?,?,?)", verifiers)
        con.commit()
    return path


def _connect_ro() -> sqlite3.Connection:
    """Koneksi READ-ONLY; alat tidak dapat mengubah database."""
    if not DB_PATH.exists():
        init_db()
    con = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def _business_days(start: date, end: date) -> int:
    """Jumlah hari kerja (Senin-Jumat) setelah `start` hingga `end` inklusif."""
    days, cur = 0, start
    while cur < end:
        cur += timedelta(days=1)
        if cur.weekday() < 5:
            days += 1
    return days


def _idr(n: int) -> str:
    return "Rp" + f"{n:,}".replace(",", ".")


# --------------------------------------------------------------------------- #
# 2. GRAF TRIASE MILESTONE 1 (UCS & A*)
# --------------------------------------------------------------------------- #
# edge: (u, v) -> (bobot c(u,v), biaya staf IDR, estimasi SLA jam)   [Tabel 3.2 Milestone 1]
EDGES = {
    ("Submitted", "DocCheck"): (1.0, 25_000, 4),
    ("DocCheck", "PolicyValidation"): (2.0, 50_000, 8),
    ("PolicyValidation", "RiskScoring"): (2.0, 50_000, 8),
    ("RiskScoring", "FastTrack"): (3.0, 50_000, 4),
    ("RiskScoring", "StandardReview"): (5.0, 150_000, 24),
    ("RiskScoring", "FraudInvestigation"): (9.0, 350_000, 48),
    ("FastTrack", "Disbursement"): (1.0, 25_000, 4),
    ("StandardReview", "MedicalReview"): (4.0, 125_000, 16),
    ("MedicalReview", "ApprovalOfficer"): (3.0, 100_000, 12),
    ("ApprovalOfficer", "Disbursement"): (1.0, 25_000, 4),
    ("FraudInvestigation", "ApprovalOfficer"): (6.0, 200_000, 24),
    ("FraudInvestigation", "Rejected"): (2.0, 75_000, 8),
}
# heuristik admissible & consistent [Tabel 3.3 Milestone 1]
HEURISTIC = {
    "Submitted": 7.0, "DocCheck": 6.0, "PolicyValidation": 5.0, "RiskScoring": 3.0,
    "FastTrack": 1.0, "StandardReview": 3.0, "MedicalReview": 3.0, "ApprovalOfficer": 1.0,
    "FraudInvestigation": 1.0, "Disbursement": 0.0, "Rejected": 0.0,
}
ADJ: dict = {}
for (_u, _v), (_w, _s, _h) in EDGES.items():
    ADJ.setdefault(_u, []).append((_v, _w))


def graph_search(start: str, goals: set, use_heuristic: bool):
    """UCS (use_heuristic=False) atau A* (True). Return (path, cost, nodes_expanded)."""
    h = (lambda n: HEURISTIC.get(n, 0.0)) if use_heuristic else (lambda n: 0.0)
    frontier = [(h(start), 0.0, start, [start])]
    best_g, expanded = {start: 0.0}, 0
    while frontier:
        _f, g, node, path = heapq.heappop(frontier)
        if g > best_g.get(node, float("inf")):
            continue
        expanded += 1
        if node in goals:
            return path, g, expanded
        for nxt, w in ADJ.get(node, []):
            ng = g + w
            if ng < best_g.get(nxt, float("inf")):
                best_g[nxt] = ng
                heapq.heappush(frontier, (ng + h(nxt), ng, nxt, path + [nxt]))
    return None, float("inf"), expanded


# --------------------------------------------------------------------------- #
# 3. FUNGSI ALAT (fungsi biasa agar mudah diuji pytest, didaftarkan ke MCP di bawah)
# --------------------------------------------------------------------------- #
def check_policy_status(
    policy_id: Annotated[str, Field(pattern=POLICY_ID_PATTERN,
                                    description="ID polis, format POL-XXXX (contoh: POL-1001)")],
    claim_amount_idr: Annotated[Optional[int], Field(
        ge=0, le=10_000_000_000,
        description="(Opsional) nominal klaim dalam Rupiah untuk dicek terhadap sisa plafon")] = None,
) -> dict:
    """Cek status polis nasabah: keaktifan, penyelesaian masa tunggu, dan sisa plafon.
    Dipakai pada checkpoint PolicyValidation. Mengembalikan 'claimable' beserta alasan penolakan."""
    with closing(_connect_ro()) as con:
        row = con.execute("SELECT * FROM policies WHERE policy_id = ?", (policy_id,)).fetchone()
    if row is None:
        raise ToolError(f"Polis '{policy_id}' tidak ditemukan di database. "
                        "Pastikan ID benar (format POL-XXXX); jangan menebak ID lain.")
    waiting_end = date.fromisoformat(row["start_date"]) + timedelta(days=row["waiting_period_days"])
    waiting_done = date.today() >= waiting_end
    remaining = row["plafon_idr"] - row["used_idr"]
    reasons = []
    if row["status"] != "ACTIVE":
        reasons.append(f"Status polis {row['status']} (bukan ACTIVE)")
    if not waiting_done:
        reasons.append(f"Masa tunggu {row['waiting_period_days']} hari belum selesai "
                       f"(berakhir {waiting_end.isoformat()})")
    if remaining <= 0:
        reasons.append("Plafon habis")
    if claim_amount_idr is not None and claim_amount_idr > remaining:
        reasons.append(f"Nominal klaim {_idr(claim_amount_idr)} melebihi sisa plafon {_idr(remaining)}")
    return {
        "policy_id": row["policy_id"], "holder_name": row["holder_name"], "status": row["status"],
        "start_date": row["start_date"], "waiting_period_days": row["waiting_period_days"],
        "waiting_period_completed": waiting_done, "waiting_period_end": waiting_end.isoformat(),
        "plafon_idr": row["plafon_idr"], "used_idr": row["used_idr"],
        "remaining_plafon_idr": remaining, "remaining_plafon_text": _idr(remaining),
        "claimable": not reasons, "rejection_reasons": reasons,
    }


def get_claim_status(
    claim_id: Annotated[str, Field(pattern=CLAIM_ID_PATTERN,
                                   description="ID klaim, format CLM-XXXXX (contoh: CLM-00002)")],
) -> dict:
    """Ambil status klaim saat ini (checkpoint), nominal, skor risiko, dan pemantauan SLA
    (hari kerja berjalan vs batas 14 hari kerja)."""
    with closing(_connect_ro()) as con:
        row = con.execute(
            "SELECT c.*, p.holder_name FROM claims c JOIN policies p USING(policy_id) "
            "WHERE c.claim_id = ?", (claim_id,)).fetchone()
    if row is None:
        raise ToolError(f"Klaim '{claim_id}' tidak ditemukan di database. "
                        "Pastikan ID benar (format CLM-XXXXX); jangan menebak ID lain.")
    final = row["checkpoint"] in ("Disbursement", "Rejected")
    elapsed = _business_days(date.fromisoformat(row["submitted_at"]), date.today())
    return {
        "claim_id": row["claim_id"], "policy_id": row["policy_id"], "holder_name": row["holder_name"],
        "claim_type": row["claim_type"], "amount_idr": row["amount_idr"], "amount_text": _idr(row["amount_idr"]),
        "hospital_id": row["hospital_id"], "diagnosis_icd10": row["diagnosis_icd10"],
        "current_checkpoint": row["checkpoint"], "is_final": final,
        "risk_score": row["risk_score"], "complexity": row["complexity"],
        "submitted_at": row["submitted_at"], "business_days_elapsed": elapsed,
        "sla_limit_business_days": SLA_LIMIT_BUSINESS_DAYS,
        "sla_breached": (elapsed > SLA_LIMIT_BUSINESS_DAYS) and not final,
        "sla_days_remaining": None if final else max(0, SLA_LIMIT_BUSINESS_DAYS - elapsed),
    }


_ROLE_RANK = {"JUNIOR": 0, "SENIOR": 1, "MEDICAL_ADVISOR": 2, "FRAUD_INVESTIGATOR": 2}


def _role_ok(role: str, claim_type: str) -> bool:
    """Aturan V_role Milestone 2."""
    if claim_type == "SURGICAL":
        return role == "MEDICAL_ADVISOR"
    if claim_type == "FRAUD_SUSPECT":
        return role == "FRAUD_INVESTIGATOR"
    if claim_type == "INPATIENT":
        return _ROLE_RANK[role] >= 1
    return True  # OUTPATIENT: siapa saja


def find_eligible_verifiers(
    claim_id: Annotated[str, Field(pattern=CLAIM_ID_PATTERN,
                                   description="ID klaim, format CLM-XXXXX")],
) -> dict:
    """Cari verifikator yang memenuhi hard constraint Milestone 2 untuk suatu klaim:
    kompetensi (V_role), plafon wewenang (V_auth), konflik kepentingan (V_conf),
    dan kapasitas beban harian. Mengembalikan daftar eligible + alasan yang tidak eligible."""
    with closing(_connect_ro()) as con:
        c = con.execute("SELECT * FROM claims WHERE claim_id = ?", (claim_id,)).fetchone()
        if c is None:
            raise ToolError(f"Klaim '{claim_id}' tidak ditemukan di database (format CLM-XXXXX).")
        vs = con.execute("SELECT * FROM verifiers ORDER BY verifier_id").fetchall()
    eligible, rejected = [], []
    for v in vs:
        why = []
        if not _role_ok(v["role"], c["claim_type"]):
            why.append(f"V_role: peran {v['role']} tidak boleh menangani klaim {c['claim_type']}")
        if c["amount_idr"] > v["max_claim_amount_idr"]:
            why.append(f"V_auth: nominal {_idr(c['amount_idr'])} > wewenang {_idr(v['max_claim_amount_idr'])}")
        if c["hospital_id"] in [h for h in v["affiliated_hospitals"].split(",") if h]:
            why.append(f"V_conf: berafiliasi dengan {c['hospital_id']} (konflik kepentingan)")
        if v["current_claims"] + 1 > v["max_daily_claims"]:
            why.append("Kapasitas: jumlah berkas harian penuh")
        if v["current_workload"] + c["complexity"] > v["max_daily_workload"]:
            why.append(f"Kapasitas: beban {v['current_workload']}+{c['complexity']} "
                       f"> batas {v['max_daily_workload']}")
        entry = {"verifier_id": v["verifier_id"], "name": v["name"], "role": v["role"]}
        if why:
            rejected.append({**entry, "reasons": why})
        else:
            eligible.append({**entry, "current_workload": v["current_workload"],
                             "workload_after": v["current_workload"] + c["complexity"],
                             "max_daily_workload": v["max_daily_workload"]})
    eligible.sort(key=lambda e: e["current_workload"])  # beban terendah lebih dulu (keadilan beban)
    return {"claim_id": c["claim_id"], "claim_type": c["claim_type"], "amount_idr": c["amount_idr"],
            "hospital_id": c["hospital_id"], "complexity": c["complexity"],
            "eligible_count": len(eligible), "eligible_verifiers": eligible,
            "recommended_verifier": eligible[0]["verifier_id"] if eligible else None,
            "not_eligible": rejected}


def calculate_claim_route(
    risk_score: Annotated[float, Field(ge=0.0, le=1.0, description="Skor risiko klaim, rentang 0.0 - 1.0")],
    fraud_confirmed: Annotated[bool, Field(
        description="Hanya relevan untuk risiko TINGGI: True bila fraud terbukti (akhir = Rejected), "
                    "False bila anomali terklarifikasi sah (akhir = Disbursement)")] = False,
    algorithm: Annotated[Literal["astar", "ucs"], Field(
        description="Algoritma pencarian: 'astar' (A*) atau 'ucs' (Uniform Cost Search)")] = "astar",
) -> dict:
    """Hitung rute triase klaim berbiaya minimum pada graf Milestone 1 dengan UCS/A*.
    Tingkat risiko menentukan cabang: RENDAH->FastTrack, SEDANG->StandardReview,
    TINGGI (>=0.65)->FraudInvestigation."""
    if risk_score >= FRAUD_RISK_THRESHOLD:
        tier, branch = "TINGGI", "FraudInvestigation"
    elif risk_score >= LOW_RISK_THRESHOLD:
        tier, branch = "SEDANG", "StandardReview"
    else:
        tier, branch = "RENDAH", "FastTrack"
    goal = {"Rejected"} if (tier == "TINGGI" and fraud_confirmed) else {"Disbursement"}
    p1, c1, n1 = graph_search("Submitted", {branch}, use_heuristic=False)  # jalur ke cabang unik
    p2, c2, n2 = graph_search(branch, goal, use_heuristic=(algorithm == "astar"))
    if p1 is None or p2 is None:  # defensif; tidak terjadi pada graf saat ini
        raise ToolError("Rute tidak ditemukan pada graf triase.")
    path = p1 + p2[1:]
    legs = [{"from": a, "to": b, "weight": EDGES[(a, b)][0],
             "staff_cost_idr": EDGES[(a, b)][1], "sla_hours": EDGES[(a, b)][2]}
            for a, b in zip(path, path[1:])]
    return {"risk_score": risk_score, "risk_tier": tier, "algorithm": algorithm.upper(),
            "path": path, "final_state": path[-1], "total_cost": round(c1 + c2, 2),
            "total_staff_cost_idr": sum(l["staff_cost_idr"] for l in legs),
            "total_sla_hours": sum(l["sla_hours"] for l in legs),
            "nodes_expanded": n1 + n2, "legs": legs,
            "note": "Bobot graf bersifat ilustratif (Milestone 1)."}


# --------------------------------------------------------------------------- #
# 4. PENDAFTARAN KE FASTMCP
# --------------------------------------------------------------------------- #
mcp = FastMCP(
    name="ClaimWiseTools",
    instructions="Alat operasional klaim asuransi kesehatan Inhealth: status polis, status klaim, "
                 "pencarian verifikator, dan perhitungan rute triase.",
)
_READ_ONLY = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
for _fn in (check_policy_status, get_claim_status, find_eligible_verifiers, calculate_claim_route):
    mcp.tool(_fn, annotations=_READ_ONLY)

if __name__ == "__main__":
    if "--init-db" in sys.argv:
        print(f"Database dibuat ulang: {init_db(force=True)}")
    else:
        init_db()
        mcp.run(show_banner=False)  # transport stdio
