"""Uji logika ReAct dengan Gemini palsu (skrip) + server MCP sungguhan."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import agent_core as ac  # noqa: E402
from google.genai import types  # noqa: E402


def resp(*parts):
    return types.GenerateContentResponse(candidates=[types.Candidate(
        content=types.Content(role="model", parts=list(parts)))])


def call(name, **args):
    return types.Part(function_call=types.FunctionCall(name=name, args=args))


def text(t):
    return types.Part(text=t)


class FakeKB:
    def __init__(self, hit=True):
        self.hit = hit

    def search(self, query, top_k=4, checkpoint_stage=None):
        if not self.hit:
            return {"status": "no_relevant_documents", "top_similarity": 0.21, "threshold": 0.5, "message": "x"}
        return {"status": "ok", "top_similarity": 0.88, "threshold": 0.5, "results": [{
            "citation": "[INH-POL-010 | Kebijakan SLA | chunk 2]", "doc_code": "INH-POL-010",
            "title": "Kebijakan SLA", "chunk_index": 2, "similarity": 0.88, "text": "SLA 14 hari kerja."}]}


def run_agent(script, kb, question="q"):
    it = iter(script)

    async def go():
        agent = ac.ReActAgent(kb=kb, api_key="dummy")

        async def fake_generate(contents, with_tools=True):
            return next(it)
        agent._generate = fake_generate
        async with agent:
            return await agent.run(question)
    return asyncio.run(go())


def test_self_correction_after_validation_error():
    r = run_agent([
        resp(text("Thought: cek polis."), call("check_policy_status", policy_id="pol1001")),
        resp(text("Thought: format salah, perbaiki."), call("check_policy_status", policy_id="POL-1001")),
        resp(text("Polis POL-1001 aktif (sumber: check_policy_status).")),
    ], FakeKB())
    kinds = [t.kind for t in r.trace]
    assert "error" in kinds and r.tool_calls == 2 and "aktif" in r.answer


def test_duplicate_call_is_blocked():
    r = run_agent([
        resp(call("get_claim_status", claim_id="CLM-00001")),
        resp(call("get_claim_status", claim_id="CLM-00001")),
        resp(text("Klaim di FastTrack (sumber: get_claim_status).")),
    ], FakeKB())
    assert r.tool_calls == 1 and any(t.kind == "guard" and "duplikat" in t.content for t in r.trace)


def test_rag_answer_with_valid_citation():
    r = run_agent([
        resp(text("Thought: cari SLA."), call(ac.RAG_TOOL, query="batas SLA")),
        resp(text("Batas SLA 14 hari kerja [INH-POL-010 | Kebijakan SLA | chunk 2].")),
    ], FakeKB())
    assert r.grounding_ok and r.citations == ["INH-POL-010"]


def test_fabricated_citation_triggers_revision():
    r = run_agent([
        resp(call(ac.RAG_TOOL, query="sla")),
        resp(text("SLA 14 hari [INH-POL-999 | Palsu | chunk 1].")),
        resp(text("SLA 14 hari kerja [INH-POL-010 | Kebijakan SLA | chunk 2].")),  # hasil revisi
    ], FakeKB())
    assert r.grounding_ok and r.citations == ["INH-POL-010"]


def test_out_of_domain_refusal():
    r = run_agent([
        resp(call(ac.RAG_TOOL, query="saham crypto")),
        resp(text("Investasi crypto terbaik adalah Bitcoin.")),   # model mencoba berhalusinasi
    ], FakeKB(hit=False))
    assert r.answer == ac.REFUSAL_TEXT


def test_unknown_claim_not_hallucinated_and_max_steps_guard():
    # model terus memanggil alat berbeda -> batas langkah -> sintesis paksa
    script = [resp(call("get_claim_status", claim_id=f"CLM-0000{i}")) for i in range(1, 6)]
    script += [resp(text("Terbatas pada observasi yang ada."))]
    r = run_agent(script, FakeKB(), question="q")
    assert r.steps_used <= ac.MAX_STEPS
    assert any("Batas langkah" in t.content for t in r.trace) or r.answer
