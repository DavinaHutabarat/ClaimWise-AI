"""Uji unit dan integrasi antarmuka Gradio (app.py)."""
import asyncio
import sys
from pathlib import Path

from google.genai import types

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import agent_core as ac  # noqa: E402
import app as cw_app  # noqa: E402


def test_build_app_without_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    health = cw_app.check_system_health()
    assert health["api_key_set"] is False
    assert any("GEMINI_API_KEY" in x for x in health["issues"])
    demo = cw_app.build_app()
    assert demo is not None


def test_render_helpers_and_citation_selection():
    statuses = ac.ReActAgent._init_tool_statuses()
    statuses[ac.RAG_TOOL]["status"] = "success"
    statuses["check_policy_status"]["status"] = "running"
    statuses["get_claim_status"]["status"] = "error"
    html_tools = cw_app.render_tool_status_html(statuses)
    assert "Berhasil" in html_tools and "Berjalan" in html_tools and "Gagal" in html_tools

    statuses_ood = ac.ReActAgent._init_tool_statuses()
    statuses_ood[ac.RAG_TOOL]["status"] = "no_relevant_documents"
    html_ood = cw_app.render_tool_status_html(statuses_ood)
    assert "Tidak relevan" in html_ood and "cw-tag-warn" in html_ood and "Berhasil" not in html_ood

    trace = [
        ac.TraceStep(1, "thought", "Cek aturan <script>alert(1)</script>"),
        ac.TraceStep(1, "action", "search_knowledge_base({'query': 'SLA'})"),
        ac.TraceStep(1, "observation", "Ditemukan 1 chunk."),
    ]
    trace_html = cw_app.render_trace_details_html(trace, opened=True)
    assert "<details" in trace_html and "&lt;script&gt;" in trace_html

    chunks = [
        {
            "doc_code": "INH-POL-010",
            "title": "Kebijakan SLA",
            "section_title": "Pasal 2",
            "doc_type": "Kebijakan",
            "chunk_index": 5,
            "similarity": 0.9093,
            "text": "Batas SLA adalah 14 hari kerja.",
        },
        {
            "doc_code": "INH-SOP-002",
            "title": "SOP Validasi Polis",
            "section_title": "Pasal 5",
            "doc_type": "SOP",
            "chunk_index": 2,
            "similarity": 0.8738,
            "text": "Masa tunggu polis standar 30 hari.",
        },
    ]
    c2 = cw_app.format_citation_choice(chunks[1], 1)
    detail = cw_app.on_select_citation(c2, chunks)
    assert "INH-SOP-002" in detail and "Masa tunggu polis standar 30 hari." in detail


def test_human_agency_review_and_reset():
    history = [
        {"role": "user", "content": "Berapa batas SLA?"},
        {"role": "assistant", "content": "14 hari kerja [INH-POL-010 | Kebijakan SLA | chunk 5]."},
    ]
    recs, status, log_md = cw_app.handle_review_action("Disetujui", "Sesuai SOP terbaru", history, [])
    assert len(recs) == 1 and recs[0]["decision"] == "Disetujui"
    assert "Disetujui Staf" in status and "Sesuai SOP terbaru" in log_md

    recs2, status2, _ = cw_app.handle_review_action("Ditandai untuk Ditinjau", "Perlu cek lampiran", history, recs)
    assert len(recs2) == 2 and "Ditandai" in status2

    out = cw_app.reset_conversation("sid-1")
    assert out[0] == [] and "Percakapan baru siap" in out[3]


def test_chat_stream_handler_empty_long_and_streaming(tmp_path):
    async def collect(q, hist=None, factory=None):
        frames = []
        async for frame in cw_app.chat_stream_handler(q, hist or [], "test-sid", agent_factory=factory):
            frames.append(frame)
        return frames

    empty_frames = asyncio.run(collect("   "))
    assert empty_frames[0][0] == [] and "kosong" in empty_frames[0][3].lower()

    long_frames = asyncio.run(collect("x" * (ac.MAX_INPUT_CHARS + 5)))
    assert "panjang" in long_frames[0][1 + 2].lower() or "panjang" in long_frames[0][0][-1]["content"].lower()

    class FakeKB:
        def search(self, query, top_k=4, checkpoint_stage=None):
            return {
                "status": "ok",
                "top_similarity": 0.91,
                "threshold": ac.SIM_THRESHOLD,
                "results": [{
                    "citation": "[INH-POL-010 | Kebijakan SLA | chunk 5]",
                    "doc_code": "INH-POL-010",
                    "doc_id": "10_kebijakan_sla",
                    "doc_type": "Kebijakan",
                    "section_title": "Pasal 2",
                    "title": "Kebijakan SLA",
                    "chunk_index": 5,
                    "similarity": 0.91,
                    "text": "Target SLA 14 hari kerja.",
                }],
            }

    def make_fake_agent():
        agent = ac.ReActAgent(kb=FakeKB(), api_key="dummy", mcp_script=tmp_path / "none.py")

        async def fake_gen(contents, with_tools=True):
            return types.GenerateContentResponse(candidates=[types.Candidate(
                content=types.Content(role="model", parts=[
                    types.Part(text="Thought: cari SLA."),
                    types.Part(function_call=types.FunctionCall(name=ac.RAG_TOOL, args={"query": "SLA"})),
                ])
            )])

        async def fake_stream(contents, with_tools=True):
            for part in ["Target SLA ", "14 hari kerja [INH-POL-010 | Kebijakan SLA | chunk 5]."]:
                yield types.GenerateContentResponse(candidates=[types.Candidate(
                    content=types.Content(role="model", parts=[types.Part(text=part)])
                )])

        agent._generate = fake_gen
        agent._generate_stream = fake_stream
        return agent

    frames = asyncio.run(collect("Berapa SLA?", factory=make_fake_agent))
    final = frames[-1]
    assert "14 hari kerja" in final[0][-1]["content"]
    assert "<details" in final[4]
    assert "Berhasil" in final[5]
    assert len(final[8]) == 1 and final[8][0]["doc_code"] == "INH-POL-010"


def test_chat_stream_handler_rag_no_relevant_documents_badge(tmp_path):
    class FakeOODKB:
        def search(self, query, top_k=4, checkpoint_stage=None):
            return {
                "status": "no_relevant_documents",
                "top_similarity": 0.8008,
                "threshold": ac.SIM_THRESHOLD,
                "message": "Tidak relevan",
            }

    def make_ood_agent():
        agent = ac.ReActAgent(kb=FakeOODKB(), api_key="dummy", mcp_script=tmp_path / "none.py")

        async def fake_gen(contents, with_tools=True):
            return types.GenerateContentResponse(candidates=[types.Candidate(
                content=types.Content(role="model", parts=[
                    types.Part(text="Thought: cari di basis pengetahuan."),
                    types.Part(function_call=types.FunctionCall(name=ac.RAG_TOOL, args={"query": "saham crypto"})),
                ])
            )])

        async def fake_stream(contents, with_tools=True):
            yield types.GenerateContentResponse(candidates=[types.Candidate(
                content=types.Content(role="model", parts=[types.Part(text="Tidak ada informasi.")])
            )])

        agent._generate = fake_gen
        agent._generate_stream = fake_stream
        return agent

    async def collect():
        frames = []
        async for frame in cw_app.chat_stream_handler(
            "Bagaimana cara investasi saham crypto terbaik?", [], "ood-sid", agent_factory=make_ood_agent
        ):
            frames.append(frame)
        return frames

    frames = asyncio.run(collect())
    final = frames[-1]
    tool_html = final[5]
    assert final[0][-1]["content"] == ac.REFUSAL_TEXT
    assert "Tidak relevan" in tool_html
    assert "cw-tag-warn" in tool_html
    assert "cw-tag-success" not in tool_html
    assert "Berhasil" not in tool_html


def test_warmup_rag_runs_synchronously_before_launch(monkeypatch, capsys):
    events = []

    class DummyKB:
        def _load(self):
            events.append("load")

        def search(self, query, top_k=4, checkpoint_stage=None):
            events.append(("search", query, top_k))
            return {"status": "ok", "top_similarity": 0.9, "results": []}

    class DummyDemo:
        def queue(self, **_kwargs):
            return self

        def launch(self, **_kwargs):
            events.append("launch")

    monkeypatch.setattr(cw_app.ms, "init_db", lambda: events.append("init_db"))
    monkeypatch.setattr(cw_app, "build_app", lambda: DummyDemo())
    monkeypatch.setattr(cw_app, "get_kb", lambda: DummyKB())

    cw_app.main()
    captured = capsys.readouterr()

    assert "RAG siap" in captured.out
    assert events[0] == "init_db"
    assert events[1] == "load"
    assert events[2][0] == "search"
    assert events[3] == "launch"
