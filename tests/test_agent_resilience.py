"""Uji streaming token, multi-turn history, pembatalan, dan ketahanan galat agent_core."""
import asyncio
import sys
from pathlib import Path

import pytest
from google.genai import errors as genai_errors
from google.genai import types

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import agent_core as ac  # noqa: E402


def _resp(*parts):
    return types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role="model", parts=list(parts)))]
    )


class FakeKB:
    def __init__(self, hit=True):
        self.hit = hit

    def search(self, query, top_k=4, checkpoint_stage=None):
        if not self.hit:
            return {
                "status": "no_relevant_documents",
                "top_similarity": 0.78,
                "threshold": ac.SIM_THRESHOLD,
                "message": "Tidak relevan",
            }
        return {
            "status": "ok",
            "top_similarity": 0.90,
            "threshold": ac.SIM_THRESHOLD,
            "results": [{
                "citation": "[INH-POL-010 | Kebijakan SLA | chunk 5]",
                "doc_code": "INH-POL-010",
                "doc_id": "10_kebijakan_sla",
                "doc_type": "Kebijakan",
                "section_title": "Pasal 2: Target SLA",
                "title": "Kebijakan SLA",
                "chunk_index": 5,
                "similarity": 0.90,
                "text": "Target SLA internal Inhealth adalah 14 hari kerja.",
            }],
        }


def test_missing_api_key_raises_clear_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        ac.ReActAgent(kb=FakeKB(), api_key="")


def test_empty_and_too_long_input_handled_gracefully():
    async def go():
        agent = ac.ReActAgent(kb=FakeKB(), api_key="dummy", max_input_chars=50)
        r_empty = await agent.run("   ")
        r_long = await agent.run("a" * 51)
        return r_empty, r_long

    r_empty, r_long = asyncio.run(go())
    assert "kosong" in r_empty.answer.lower() and r_empty.error
    assert "panjang" in r_long.answer.lower() and r_long.error


def test_missing_chromadb_handled_without_crash(tmp_path):
    kb = ac.KnowledgeBase(persist_dir=tmp_path / "tidak_ada", collection_name="claimwise_e5_A")
    agent = ac.ReActAgent(kb=kb, api_key="dummy")
    payload, ok = asyncio.run(agent._execute(ac.RAG_TOOL, {"query": "SLA"}))
    assert not ok and "tidak ditemukan" in payload["error"].lower()


def test_dead_mcp_server_handled_gracefully(tmp_path):
    missing_script = tmp_path / "mcp_mati.py"

    async def go():
        agent = ac.ReActAgent(kb=FakeKB(), api_key="dummy", mcp_script=missing_script)
        async with agent:
            assert agent.mcp_available is False
            assert "tidak ditemukan" in agent.mcp_error.lower()
            payload, ok = await agent._execute("check_policy_status", {"policy_id": "POL-1001"})
            return payload, ok

    payload, ok = asyncio.run(go())
    assert not ok and "tidak" in payload["error"].lower()


def test_quota_429_and_timeout_return_friendly_error():
    async def go_429():
        agent = ac.ReActAgent(kb=FakeKB(), api_key="dummy")

        async def fail_429(contents, with_tools=True):
            raise genai_errors.APIError(429, {"error": {"message": "RESOURCE_EXHAUSTED"}})

        agent._generate = fail_429
        return await agent.run("Berapa SLA?")

    async def go_timeout():
        agent = ac.ReActAgent(kb=FakeKB(), api_key="dummy")

        async def fail_to(contents, with_tools=True):
            raise asyncio.TimeoutError()

        agent._generate = fail_to
        return await agent.run("Berapa SLA?")

    r429 = asyncio.run(go_429())
    rto = asyncio.run(go_timeout())
    assert "429" in r429.answer or "kuota" in r429.answer.lower()
    assert "timeout" in rto.answer.lower() or "batas waktu" in rto.answer.lower()


def test_run_stream_tokens_grounding_and_multiturn_history(tmp_path):
    captured_contents = []

    async def go():
        # Gunakan skrip dummy agar uji streaming tidak tergantung stdio eksternal; fokus ke stream & grounding
        agent = ac.ReActAgent(kb=FakeKB(), api_key="dummy", mcp_script=tmp_path / "no_mcp.py")

        async def fake_generate(contents, with_tools=True):
            captured_contents.append(list(contents))
            return _resp(
                types.Part(text="Thought: cari aturan SLA."),
                types.Part(function_call=types.FunctionCall(name=ac.RAG_TOOL, args={"query": "SLA"})),
            )

        stream_calls = 0

        async def fake_stream(contents, with_tools=True):
            nonlocal stream_calls
            stream_calls += 1
            if stream_calls == 1:
                # Jawaban stream pertama sengaja tanpa sitasi agar memicu verifikasi pasca-stream
                for tok in ["Batas SLA ", "14 hari kerja."]:
                    yield _resp(types.Part(text=tok))
            else:
                for tok in ["Batas SLA ", "14 hari kerja [INH-POL-010 | Kebijakan SLA | chunk 5]."]:
                    yield _resp(types.Part(text=tok))

        agent._generate = fake_generate
        agent._generate_stream = fake_stream

        events = []
        history = [
            {"role": "user", "content": "Halo"},
            {"role": "assistant", "content": "Halo, ada yang bisa dibantu?"},
        ]
        async with agent:
            async for ev in agent.run_stream("Berapa SLA?", history=history):
                events.append(ev)
        return events

    events = asyncio.run(go())
    token_events = [e for e in events if e["type"] == "token"]
    citation_events = [e for e in events if e["type"] == "citations"]
    done_ev = [e for e in events if e["type"] == "done"][-1]["result"]

    assert len(token_events) >= 2
    assert len(citation_events) == 1 and citation_events[0]["chunks"][0]["doc_code"] == "INH-POL-010"
    assert done_ev.grounding_ok is True
    assert "INH-POL-010" in done_ev.citations
    assert len(captured_contents[0]) == 3  # 2 riwayat + 1 pertanyaan baru


def test_run_stream_cancellation_stops_cleanly(tmp_path):
    async def go():
        agent = ac.ReActAgent(kb=FakeKB(), api_key="dummy", mcp_script=tmp_path / "no_mcp.py")
        cancel = asyncio.Event()

        async def fake_generate(contents, with_tools=True):
            return _resp(
                types.Part(function_call=types.FunctionCall(name=ac.RAG_TOOL, args={"query": "SLA"}))
            )

        async def fake_stream(contents, with_tools=True):
            yield _resp(types.Part(text="Sebagian "))
            cancel.set()
            yield _resp(types.Part(text="tidak boleh lanjut"))

        agent._generate = fake_generate
        agent._generate_stream = fake_stream

        events = []
        async with agent:
            async for ev in agent.run_stream("Berapa SLA?", cancel_event=cancel):
                events.append(ev)
        return [e for e in events if e["type"] == "done"][-1]["result"]

    res = asyncio.run(go())
    assert res.aborted is True
    assert "dihentikan" in res.answer.lower()
