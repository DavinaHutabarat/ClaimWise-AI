"""Uji unit alat MCP (tanpa API key / jaringan)."""
import sys
from pathlib import Path

import pytest
from fastmcp.exceptions import ToolError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mcp_server as ms  # noqa: E402


@pytest.fixture(autouse=True)
def tmp_db(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    ms.init_db(path, force=True)
    monkeypatch.setattr(ms, "DB_PATH", path)


def test_policy_waiting_period_not_completed():
    r = ms.check_policy_status("POL-1002", 18_000_000)
    assert r["claimable"] is False and r["waiting_period_completed"] is False


def test_policy_active_claimable():
    assert ms.check_policy_status("POL-1001", 5_000_000)["claimable"] is True


def test_policy_amount_exceeds_remaining_plafon():
    r = ms.check_policy_status("POL-1004", 10_000_000)  # sisa 5 juta
    assert not r["claimable"] and any("plafon" in x.lower() for x in r["rejection_reasons"])


def test_policy_expired_and_suspended():
    assert not ms.check_policy_status("POL-1003")["claimable"]
    assert not ms.check_policy_status("POL-1005")["claimable"]


def test_unknown_ids_raise_toolerror():
    with pytest.raises(ToolError):
        ms.check_policy_status("POL-9999")
    with pytest.raises(ToolError):
        ms.get_claim_status("CLM-99999")


def test_sql_injection_is_inert():
    with pytest.raises(ToolError):
        ms.get_claim_status("CLM-00001' OR '1'='1")


def test_claim_sla_breach():
    r = ms.get_claim_status("CLM-00003")  # 24 hari kalender -> > 14 hari kerja
    assert r["sla_breached"] is True
    assert ms.get_claim_status("CLM-00005")["sla_breached"] is False  # sudah final


def test_surgical_only_medical_advisor():
    r = ms.find_eligible_verifiers("CLM-00003")
    assert [v["verifier_id"] for v in r["eligible_verifiers"]] == ["V-03"]


def test_fraud_only_fraud_investigator():
    r = ms.find_eligible_verifiers("CLM-00004")
    assert [v["verifier_id"] for v in r["eligible_verifiers"]] == ["V-04"]


def test_conflict_of_interest_and_capacity():
    r = ms.find_eligible_verifiers("CLM-00006")  # RS-003, kompleksitas 3
    ids = [v["verifier_id"] for v in r["eligible_verifiers"]]
    assert "V-05" not in ids and "V-01" not in ids  # V-05 konflik; V-01 Junior tak boleh rawat inap


@pytest.mark.parametrize("risk,confirmed,cost,final", [
    (0.10, False, 9.0, "Disbursement"),
    (0.50, False, 18.0, "Disbursement"),
    (0.90, False, 21.0, "Disbursement"),
    (0.90, True, 16.0, "Rejected"),
])
def test_route_costs_match_milestone1(risk, confirmed, cost, final):
    r = ms.calculate_claim_route(risk, confirmed, "astar")
    assert r["total_cost"] == cost and r["final_state"] == final


def test_astar_equals_ucs_cost():
    for rs in (0.1, 0.5, 0.9):
        assert ms.calculate_claim_route(rs, False, "astar")["total_cost"] == \
               ms.calculate_claim_route(rs, False, "ucs")["total_cost"]


def test_heuristic_admissible_and_consistent():
    for (u, v), (w, _s, _h) in ms.EDGES.items():
        assert ms.HEURISTIC[u] <= w + ms.HEURISTIC[v]
