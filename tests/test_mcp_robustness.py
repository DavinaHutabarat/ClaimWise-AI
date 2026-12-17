"""Uji ketahanan MCP server (FastMCP + SQLite) & integrasi end-to-end ChromaDB-FastMCP-SQLite."""
import asyncio
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pytest
from fastmcp import Client
from fastmcp.client.transports import PythonStdioTransport
from fastmcp.exceptions import ToolError
from google.genai import types

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import agent_core as ac  # noqa: E402
import mcp_server as ms  # noqa: E402


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    db_path = tmp_path / "robust_test.db"
    ms.init_db(db_path, force=True)
    monkeypatch.setattr(ms, "DB_PATH", db_path)
    return db_path


def _stdio_client(db_path: Path) -> Client:
    transport = PythonStdioTransport(
        ms.__file__,
        python_cmd=sys.executable,
        env={"CLAIMWISE_DB": str(db_path)},
    )
    return Client(transport)


# --------------------------------------------------------------------------- #
# 1. INPUT SALAH (FORMAT, TIPE, BATAS NILAI)
# --------------------------------------------------------------------------- #
def test_mcp_invalid_inputs_via_fastmcp_stdio(tmp_path):
    db_path = tmp_path / "invalid_input.db"
    ms.init_db(db_path, force=True)

    async def go():
        async with _stdio_client(db_path) as client:
            r_fmt = await client.call_tool("check_policy_status", {"policy_id": "pol1001"}, raise_on_error=False)
            r_neg = await client.call_tool(
                "check_policy_status", {"policy_id": "POL-1001", "claim_amount_idr": -500}, raise_on_error=False
            )
            r_big = await client.call_tool(
                "check_policy_status", {"policy_id": "POL-1001", "claim_amount_idr": 99_999_999_999}, raise_on_error=False
            )
            r_risk = await client.call_tool(
                "calculate_claim_route", {"risk_score": 1.5, "fraud_confirmed": False}, raise_on_error=False
            )
            r_algo = await client.call_tool(
                "calculate_claim_route", {"risk_score": 0.4, "algorithm": "bfs"}, raise_on_error=False
            )
            return r_fmt, r_neg, r_big, r_risk, r_algo

    results = asyncio.run(go())
    assert all(r.is_error for r in results)


# --------------------------------------------------------------------------- #
# 2. SQL INJECTION
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("payload", [
    "POL-1001' OR '1'='1",
    "POL-1001'; DROP TABLE policies; --",
    "CLM-00001' UNION SELECT * FROM claims --",
])
def test_mcp_sql_injection_blocked_and_db_intact(tmp_path, payload):
    db_path = tmp_path / "sqli.db"
    ms.init_db(db_path, force=True)

    async def go():
        async with _stdio_client(db_path) as client:
            r1 = await client.call_tool("check_policy_status", {"policy_id": payload}, raise_on_error=False)
            r2 = await client.call_tool("get_claim_status", {"claim_id": payload}, raise_on_error=False)
            r_ok = await client.call_tool("check_policy_status", {"policy_id": "POL-1001"}, raise_on_error=False)
            return r1, r2, r_ok

    r1, r2, r_ok = asyncio.run(go())
    assert r1.is_error and r2.is_error
    assert not r_ok.is_error
    data = json.loads(r_ok.content[0].text)
    assert data["policy_id"] == "POL-1001"


# --------------------------------------------------------------------------- #
# 3. ID TIDAK ADA
# --------------------------------------------------------------------------- #
def test_mcp_nonexistent_ids_return_tool_error(tmp_path):
    db_path = tmp_path / "missing_id.db"
    ms.init_db(db_path, force=True)

    async def go():
        async with _stdio_client(db_path) as client:
            rp = await client.call_tool("check_policy_status", {"policy_id": "POL-9999"}, raise_on_error=False)
            rc = await client.call_tool("get_claim_status", {"claim_id": "CLM-99999"}, raise_on_error=False)
            rv = await client.call_tool("find_eligible_verifiers", {"claim_id": "CLM-99999"}, raise_on_error=False)
            return rp, rc, rv

    rp, rc, rv = asyncio.run(go())
    for r in (rp, rc, rv):
        assert r.is_error
        assert "tidak ditemukan" in r.content[0].text.lower()


# --------------------------------------------------------------------------- #
# 4. PANGGILAN BERSAMAAN (CONCURRENT CALLS)
# --------------------------------------------------------------------------- #
def test_mcp_concurrent_tool_calls(tmp_path):
    db_path = tmp_path / "concurrent.db"
    ms.init_db(db_path, force=True)

    async def go():
        async with _stdio_client(db_path) as client:
            tasks = [
                client.call_tool("check_policy_status", {"policy_id": "POL-1001"}),
                client.call_tool("check_policy_status", {"policy_id": "POL-1002", "claim_amount_idr": 18_000_000}),
                client.call_tool("get_claim_status", {"claim_id": "CLM-00001"}),
                client.call_tool("get_claim_status", {"claim_id": "CLM-00003"}),
                client.call_tool("find_eligible_verifiers", {"claim_id": "CLM-00003"}),
                client.call_tool("find_eligible_verifiers", {"claim_id": "CLM-00004"}),
                client.call_tool("calculate_claim_route", {"risk_score": 0.12, "fraud_confirmed": False}),
                client.call_tool("calculate_claim_route", {"risk_score": 0.55, "fraud_confirmed": False}),
                client.call_tool("calculate_claim_route", {"risk_score": 0.85, "fraud_confirmed": True}),
                client.call_tool("calculate_claim_route", {"risk_score": 0.85, "fraud_confirmed": False}),
            ]
            return await asyncio.gather(*tasks)

    results = asyncio.run(go())
    assert len(results) == 10
    assert all(not r.is_error for r in results)
    assert json.loads(results[0].content[0].text)["claimable"] is True
    assert json.loads(results[1].content[0].text)["claimable"] is False
    assert json.loads(results[3].content[0].text)["sla_breached"] is True
    assert json.loads(results[8].content[0].text)["final_state"] == "Rejected"


# --------------------------------------------------------------------------- #
# 5. DATABASE READ-ONLY
# --------------------------------------------------------------------------- #
def test_database_connection_enforces_read_only(isolated_db):
    with closing(ms._connect_ro()) as con:
        row = con.execute("SELECT COUNT(*) FROM policies").fetchone()
        assert row[0] == 5
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            con.execute("INSERT INTO policies VALUES ('POL-9998','Hacker','ACTIVE','2026-01-01',30,1000,0)")
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            con.execute("UPDATE policies SET status='EXPIRED' WHERE policy_id='POL-1001'")
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            con.execute("DELETE FROM claims WHERE claim_id='CLM-00001'")


# --------------------------------------------------------------------------- #
# 6. TIMEOUT ALAT MCP
# --------------------------------------------------------------------------- #
def test_mcp_tool_timeout_handled_cleanly(tmp_path):
    slow_mcp = tmp_path / "slow_mcp.py"
    slow_mcp.write_text(
        "import time\n"
        "from fastmcp import FastMCP\n"
        "mcp = FastMCP('Slow')\n"
        "@mcp.tool\n"
        "def slow_op() -> str:\n"
        "    time.sleep(5)\n"
        "    return 'done'\n"
        "if __name__ == '__main__':\n"
        "    mcp.run(show_banner=False)\n",
        encoding="utf-8",
    )

    async def go():
        agent = ac.ReActAgent(kb=ac.KnowledgeBase(), api_key="dummy", mcp_script=slow_mcp, mcp_timeout=10.0)
        async with agent:
            assert agent.mcp_available is True
            agent.mcp_timeout = 0.8
            return await agent._execute("slow_op", {})

    payload, ok = asyncio.run(go())
    assert ok is False
    assert "timeout" in payload["error"].lower()


# --------------------------------------------------------------------------- #
# 7. SERVER MCP MATI / GAGAL START
# --------------------------------------------------------------------------- #
def test_dead_or_crashing_mcp_server_handled_cleanly(tmp_path):
    crashing_mcp = tmp_path / "crash_mcp.py"
    crashing_mcp.write_text("import sys; sys.exit(1)\n", encoding="utf-8")

    async def go():
        agent_missing = ac.ReActAgent(kb=ac.KnowledgeBase(), api_key="dummy", mcp_script=tmp_path / "absent.py")
        async with agent_missing:
            p1, ok1 = await agent_missing._execute("check_policy_status", {"policy_id": "POL-1001"})

        agent_crash = ac.ReActAgent(kb=ac.KnowledgeBase(), api_key="dummy", mcp_script=crashing_mcp, mcp_timeout=4.0)
        async with agent_crash:
            p2, ok2 = await agent_crash._execute("check_policy_status", {"policy_id": "POL-1001"})

        return agent_missing.mcp_available, ok1, p1, agent_crash.mcp_available, ok2, p2

    m_avail, ok1, p1, c_avail, ok2, p2 = asyncio.run(go())
    assert m_avail is False and ok1 is False and "tidak" in p1["error"].lower()
    assert c_avail is False and ok2 is False and "tidak" in p2["error"].lower()


# --------------------------------------------------------------------------- #
# 8. UJI UJUNG-KE-UJUNG: CHROMADB + FASTMCP + SQLITE DALAM SATU ALUR KLAIM
# --------------------------------------------------------------------------- #
def test_end_to_end_chromadb_fastmcp_sqlite_claim_flow():
    """Menguji alur nyata klaim CLM-00002 / POL-1002 dari SQLite -> FastMCP -> ChromaDB E5 -> Grounding."""
    if not ac.CHROMA_DIR.exists():
        pytest.skip("Direktori chroma_db belum dibangun di workspace.")

    ms.init_db()
    kb = ac.KnowledgeBase()  # nyata: chroma_db / claimwise_e5_A / e5 + prefix 'query: ' / 0.8395
    agent = ac.ReActAgent(kb=kb, api_key="dummy")

    async def fake_generate(contents, with_tools=True):
        # Simulasikan urutan keputusan ReAct yang memanggil MCP nyata + RAG ChromaDB nyata
        step_idx = sum(1 for c in contents if c.role == "model")
        if step_idx == 0:
            return types.GenerateContentResponse(candidates=[types.Candidate(content=types.Content(
                role="model",
                parts=[
                    types.Part(text="Thought: periksa data klaim CLM-00002 di sistem operasional."),
                    types.Part(function_call=types.FunctionCall(name="get_claim_status", args={"claim_id": "CLM-00002"})),
                ],
            ))])
        if step_idx == 1:
            return types.GenerateContentResponse(candidates=[types.Candidate(content=types.Content(
                role="model",
                parts=[
                    types.Part(text="Thought: cek kelayakan polis POL-1002 untuk nominal Rp18 juta."),
                    types.Part(function_call=types.FunctionCall(
                        name="check_policy_status", args={"policy_id": "POL-1002", "claim_amount_idr": 18_000_000}
                    )),
                ],
            ))])
        if step_idx == 2:
            return types.GenerateContentResponse(candidates=[types.Candidate(content=types.Content(
                role="model",
                parts=[
                    types.Part(text="Thought: cari aturan masa tunggu pada SOP validasi polis di basis pengetahuan."),
                    types.Part(function_call=types.FunctionCall(
                        name=ac.RAG_TOOL, args={"query": "masa tunggu SOP validasi polis"}
                    )),
                ],
            ))])

        # Ambil sitasi nyata yang benar-benar dikembalikan ChromaDB dari tool response sebelumnya
        last_citation = "[INH-SOP-002 | VALIDASI STATUS POLIS, MASA TUNGGU, DAN PLAFON MANFAAT | chunk 2]"
        for c in contents:
            for p in c.parts:
                if p.function_response and p.function_response.name == ac.RAG_TOOL:
                    res = p.function_response.response.get("result", {})
                    if res.get("results"):
                        last_citation = res["results"][0]["citation"]
                        break

        return types.GenerateContentResponse(candidates=[types.Candidate(content=types.Content(
            role="model",
            parts=[types.Part(text=(
                "Klaim CLM-00002 atas polis POL-1002 sebesar Rp18.000.000 saat ini berada di tahap "
                "PolicyValidation (sumber: get_claim_status) dan belum dapat diklaim karena masa tunggu "
                "30 hari belum selesai (sumber: check_policy_status). Berdasarkan SOP validasi polis, "
                f"peserta yang belum memenuhi masa tunggu akan ditolak pada validasi awal {last_citation}."
            ))],
        ))])

    agent._generate = fake_generate

    async def go():
        async with agent:
            return await agent.run(
                "Klaim CLM-00002 atas polis POL-1002 nilainya Rp18 juta. Apakah polisnya sudah boleh diklaim?"
            )

    res = asyncio.run(go())
    assert res.error == ""
    assert res.tool_calls == 3
    assert res.grounding_ok is True
    assert "INH-SOP-002" in res.citations
    assert len(res.retrieved_chunks) >= 1
    assert all(ch["similarity"] >= ac.SIM_THRESHOLD for ch in res.retrieved_chunks)
    assert res.tool_statuses["get_claim_status"]["status"] == "success"
    assert res.tool_statuses["check_policy_status"]["status"] == "success"
    assert res.tool_statuses[ac.RAG_TOOL]["status"] == "success"
