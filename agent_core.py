"""
agent_core.py - Milestone 4 | ClaimWise AI (PT Asuransi Kesehatan Inhealth)

Agen ReAct (Thought -> Action -> Observation) yang menggabungkan:
  * LLM        : Google Gemini 2.5 Flash via SDK resmi `google-genai`
  * RAG        : ChromaDB + Sentence-Transformers dari Milestone 3 (alat `search_knowledge_base`)
  * MCP tools  : server FastMCP `mcp_server.py` (alat operasional klaim)

Fitur kunci:
  - Agen memutuskan sendiri kapan memakai RAG dan kapan memanggil alat MCP (function calling manual,
    sehingga setiap langkah dapat direkam sebagai thought trace).
  - Self-correction: galat alat dikembalikan ke LLM sebagai Observation agar argumen diperbaiki.
  - Guard: batas langkah, deteksi panggilan duplikat (anti infinite-loop), retry galat API sementara.
  - Mitigasi halusinasi: threshold similarity 0.8395 (kalibrasi E5 Milestone 3),
    sitasi wajib [INH-XXX-000 | judul | chunk n], verifikasi sitasi terhadap
    dokumen yang benar-benar diambil, dan penolakan aman deterministik.

Pemakaian:
  python agent_core.py --query "Berapa batas waktu penyelesaian klaim?"
  python agent_core.py --chat
  python agent_core.py --run-scenarios        # menyimpan transkrip ke docs/transcripts/
"""
import argparse
import asyncio
import json
import os
import re
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv
from fastmcp import Client
from fastmcp.client.transports import PythonStdioTransport
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from src.rag.config import (
    CHROMA_DB_DIR as RAG_CHROMA_DB_DIR,
    DEFAULT_COLLECTION_NAME,
    DEFAULT_THRESHOLD,
    MODEL_E5,
    SUPPORTED_MODELS,
)

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent

# --------------------------------------------------------------------------- #
# KONFIGURASI (selaras dengan kalibrasi Milestone 3; dapat diubah lewat .env)
# --------------------------------------------------------------------------- #
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
_env_chroma = os.getenv("CHROMA_DB_DIR")
CHROMA_DIR = Path(_env_chroma) if _env_chroma else RAG_CHROMA_DB_DIR
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", DEFAULT_COLLECTION_NAME)   # claimwise_e5_A
EMBED_MODEL = os.getenv("EMBED_MODEL", MODEL_E5.model_name)                   # intfloat/multilingual-e5-small
EMBED_QUERY_PREFIX = os.getenv(
    "EMBED_QUERY_PREFIX",
    MODEL_E5.query_prefix if "e5" in EMBED_MODEL.lower() else "",
)
SIM_THRESHOLD = float(os.getenv("SIM_THRESHOLD", str(DEFAULT_THRESHOLD)))     # 0.8395 (kalibrasi M3)
TOP_K = int(os.getenv("RAG_TOP_K", "4"))
MAX_STEPS = int(os.getenv("AGENT_MAX_STEPS", "8"))
MAX_INPUT_CHARS = int(os.getenv("AGENT_MAX_INPUT_CHARS", "4000"))
LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "45.0"))
MCP_TIMEOUT_SECONDS = float(os.getenv("MCP_TIMEOUT_SECONDS", "15.0"))
MCP_SERVER_SCRIPT = BASE_DIR / "mcp_server.py"
RAG_TOOL = "search_knowledge_base"
ALL_TOOL_NAMES = (
    RAG_TOOL,
    "check_policy_status",
    "get_claim_status",
    "find_eligible_verifiers",
    "calculate_claim_route",
)

# Kode dokumen sesuai Tabel 1.1 Milestone 3 (kunci = nomor awal nama berkas / doc_id)
DOC_CODES = {
    "01": "INH-SOP-001", "02": "INH-SOP-002", "03": "INH-POL-003", "04": "INH-SOP-004",
    "05": "INH-SOP-005", "06": "INH-GDL-006", "07": "INH-POL-007", "08": "INH-POL-008",
    "09": "INH-POL-009", "10": "INH-POL-010", "11": "INH-POL-011", "12": "INH-GDL-012",
    "13": "INH-POL-013", "14": "INH-FAQ-014",
}
CITATION_RE = re.compile(r"\[(INH-[A-Z]{3}-\d{3})\b")
REFUSAL_TEXT = ("Maaf, informasi tersebut tidak ditemukan dalam basis pengetahuan internal Inhealth "
                "maupun sistem operasional klaim, sehingga saya tidak dapat menjawabnya dengan benar. "
                "Silakan ajukan pertanyaan seputar SOP, kebijakan, atau data klaim/polis Inhealth.")

SYSTEM_PROMPT = f"""Kamu adalah ClaimWise AI, Enterprise Copilot untuk PT Asuransi Kesehatan Inhealth.
Tugasmu membantu staf klaim memakai pola ReAct: nalar -> aksi (panggil alat) -> amati hasil -> ulangi -> jawab.

ALAT:
- {RAG_TOOL}: mencari SOP/kebijakan/pedoman/FAQ internal (aturan, prosedur, batas waktu, definisi).
- check_policy_status, get_claim_status, find_eligible_verifiers, calculate_claim_route: data operasional nyata
  (status polis & klaim, verifikator, rute triase).

ATURAN WAJIB:
1. Sebelum SETIAP pemanggilan alat, tulis satu kalimat singkat berawalan "Thought:" yang menjelaskan alasanmu.
2. Pertanyaan tentang aturan/prosedur/kebijakan -> WAJIB {RAG_TOOL}. Pertanyaan tentang data spesifik
   (ID polis POL-XXXX / klaim CLM-XXXXX) -> WAJIB alat operasional. Pertanyaan campuran -> pakai keduanya.
3. Jangan memanggil alat yang tidak perlu dan jangan mengulang panggilan dengan argumen yang sama.
4. Jawab HANYA dari hasil alat (Observation). Dilarang memakai pengetahuan luar atau menebak angka/ID/aturan.
5. Setiap fakta dari dokumen WAJIB disertai sitasi persis seperti field `citation` pada hasil pencarian,
   contoh: [INH-SOP-002 | SOP Validasi Polis | chunk 3]. Jangan membuat sitasi yang tidak ada di hasil.
6. Fakta dari alat operasional disebutkan sumbernya sebagai (sumber: nama_alat).
7. Jika {RAG_TOOL} berstatus "no_relevant_documents" atau alat operasional mengembalikan galat "tidak ditemukan",
   katakan dengan jujur informasi tidak ditemukan. Jangan mengarang.
8. Jika alat mengembalikan galat validasi argumen, perbaiki argumen sesuai pesan galat lalu coba lagi (maksimal sekali per alat).
9. Jawab dalam Bahasa Indonesia yang ringkas, jelas, dan profesional. Nominal ditulis format Rupiah.
"""


# --------------------------------------------------------------------------- #
# KNOWLEDGE BASE (RAG) - memakai ChromaDB hasil Milestone 3
# --------------------------------------------------------------------------- #
class KnowledgeBase:
    """Pembungkus pencarian semantik ChromaDB (cosine) dengan threshold penolakan out-of-domain."""

    def __init__(self, persist_dir=CHROMA_DIR, collection_name=CHROMA_COLLECTION,
                 embed_model=EMBED_MODEL, threshold=SIM_THRESHOLD,
                 query_prefix: Optional[str] = None):
        self.persist_dir, self.collection_name = Path(persist_dir), collection_name
        self.embed_model_name, self.threshold = embed_model, threshold
        if query_prefix is not None:
            self.query_prefix = query_prefix
        elif "e5" in str(embed_model).lower():
            self.query_prefix = MODEL_E5.query_prefix
        else:
            self.query_prefix = ""
        self._collection = None
        self._embedder = None

    def _resolve_model_alias(self) -> Optional[str]:
        low = str(self.embed_model_name).lower()
        for alias, spec in SUPPORTED_MODELS.items():
            if low == alias or low == spec.model_name.lower():
                return alias
        return None

    def _load(self):
        if self._collection is not None:
            return
        import chromadb
        from chromadb.config import Settings
        from sentence_transformers import SentenceTransformer

        if not self.persist_dir.exists():
            raise RuntimeError(
                f"Folder ChromaDB tidak ditemukan: {self.persist_dir}. "
                "Jalankan `uv run python -m src.rag.ingest --model e5 --config A` atau atur CHROMA_DB_DIR di .env."
            )
        client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=Settings(anonymized_telemetry=False),
        )
        names = [c if isinstance(c, str) else c.name for c in client.list_collections()]
        if not names:
            raise RuntimeError("ChromaDB kosong. Jalankan pipeline indexing Milestone 3 terlebih dahulu.")
        if self.collection_name not in names:
            if len(names) == 1:
                self.collection_name = names[0]
            else:  # beberapa kombinasi model/chunking: jangan menebak, salah pilih = hasil pencarian salah
                raise RuntimeError(
                    f"Collection '{self.collection_name}' tidak ditemukan. Collection tersedia: {names}. "
                    "Isi CHROMA_COLLECTION di .env dengan collection yang memakai model embedding "
                    f"{self.embed_model_name} dan konfigurasi chunking terpilih Milestone 3."
                )
        self._collection = client.get_collection(self.collection_name)
        alias = self._resolve_model_alias()
        if alias is not None:
            from src.rag.embedder import Embedder
            self._embedder = Embedder(alias)
        else:
            try:
                self._embedder = SentenceTransformer(self.embed_model_name, local_files_only=True)
            except Exception:
                self._embedder = SentenceTransformer(self.embed_model_name)

    def _encode_query(self, query: str) -> list:
        clean_q = query.strip()
        if hasattr(self._embedder, "embed_query"):
            if self.query_prefix == self._embedder.spec.query_prefix:
                return [self._embedder.embed_query(clean_q).tolist()]
            prefixed = f"{self.query_prefix}{clean_q}" if self.query_prefix else clean_q
            return self._embedder.model.encode(
                [prefixed], normalize_embeddings=True, show_progress_bar=False
            ).tolist()
        prefixed = f"{self.query_prefix}{clean_q}" if self.query_prefix else clean_q
        return self._embedder.encode([prefixed], normalize_embeddings=True).tolist()

    @staticmethod
    def doc_code(doc_id: str) -> str:
        m = re.match(r"(\d{2})", str(doc_id))
        return DOC_CODES.get(m.group(1), f"INH-DOC-{m.group(1)}") if m else "INH-DOC-000"

    def search(self, query: str, top_k: int = TOP_K, checkpoint_stage: Optional[str] = None) -> dict:
        self._load()
        top_k = max(1, min(int(top_k or TOP_K), 8))
        count = self._collection.count()
        if count == 0 or not query or not query.strip():
            return {
                "status": "no_relevant_documents",
                "top_similarity": 0.0,
                "threshold": self.threshold,
                "message": "Koleksi kosong atau kueri kosong.",
            }
        actual_k = min(top_k, count)
        emb = self._encode_query(query)
        where = {"checkpoint_stage": checkpoint_stage} if checkpoint_stage else None
        res = self._collection.query(query_embeddings=emb, n_results=actual_k, where=where,
                                     include=["documents", "metadatas", "distances"])
        if where and not res["ids"][0]:  # filter terlalu sempit -> ulangi tanpa filter
            res = self._collection.query(query_embeddings=emb, n_results=actual_k,
                                         include=["documents", "metadatas", "distances"])
        hits = []
        for text, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
            sim = round(max(0.0, min(1.0, 1.0 - float(dist))), 4)  # jarak cosine -> similarity (M3)
            meta = meta or {}
            code = meta.get("doc_code") if meta.get("doc_code") not in (None, "", "-") else self.doc_code(meta.get("doc_id", ""))
            title = meta.get("doc_title") or meta.get("title") or "Dokumen Inhealth"
            idx = meta.get("chunk_index", "?")
            hits.append({
                "citation": f"[{code} | {title} | chunk {idx}]",
                "doc_code": code,
                "doc_id": meta.get("doc_id", ""),
                "doc_type": meta.get("doc_type", ""),
                "section_title": meta.get("section_title", ""),
                "title": title,
                "chunk_index": idx,
                "similarity": sim,
                "text": text,
            })
        top_score = max((h["similarity"] for h in hits), default=0.0)
        relevant = [h for h in hits if h["similarity"] >= self.threshold]
        if top_score < self.threshold or not relevant:
            return {
                "status": "no_relevant_documents",
                "top_similarity": top_score,
                "threshold": self.threshold,
                "collection": self.collection_name,
                "message": "Tidak ada dokumen korpus yang relevan (di bawah threshold). "
                           "Jangan menjawab dari pengetahuan luar; sampaikan bahwa informasi tidak ditemukan.",
            }
        return {
            "status": "ok",
            "top_similarity": top_score,
            "threshold": self.threshold,
            "collection": self.collection_name,
            "results": relevant,
            "instruction": "Jawab hanya dari 'text' di bawah ini dan sertakan field 'citation' apa adanya.",
        }


RAG_DECLARATION = types.FunctionDeclaration(
    name=RAG_TOOL,
    description=("Cari informasi pada basis pengetahuan internal Inhealth (14 dokumen SOP, kebijakan, "
                 "pedoman, dan FAQ klaim). Gunakan untuk pertanyaan aturan, prosedur, batas waktu, atau definisi."),
    parameters_json_schema={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Kalimat pencarian dalam Bahasa Indonesia"},
            "top_k": {"type": "integer", "minimum": 1, "maximum": 8, "description": "Jumlah potongan dokumen (default 4)"},
            "checkpoint_stage": {"type": "string", "description": "(Opsional) filter tahap klaim, mis. PolicyValidation, FraudInvestigation"},
        },
        "required": ["query"],
    },
)


# --------------------------------------------------------------------------- #
# STRUKTUR DATA JEJAK
# --------------------------------------------------------------------------- #
@dataclass
class TraceStep:
    step: int
    kind: str          # thought | action | observation | error | guard | final
    content: str


@dataclass
class AgentResult:
    question: str
    answer: str
    trace: list = field(default_factory=list)
    steps_used: int = 0
    tool_calls: int = 0
    citations: list = field(default_factory=list)
    grounding_ok: bool = True
    grounding_note: str = ""
    retrieved_chunks: list = field(default_factory=list)
    tool_statuses: dict = field(default_factory=dict)
    aborted: bool = False
    error: str = ""

    def to_markdown(self) -> str:
        icon = {"thought": "Thought", "action": "Action", "observation": "Observation",
                "error": "Error (self-correction)", "guard": "Guard", "final": "Final Answer"}
        lines = [f"**Pertanyaan:** {self.question}", ""]
        for t in self.trace:
            lines.append(f"- **[Langkah {t.step}] {icon.get(t.kind, t.kind)}:** {t.content}")
        lines += ["", f"**Jawaban akhir:**", "", self.answer, "",
                  f"*Ringkasan: {self.steps_used} iterasi, {self.tool_calls} pemanggilan alat, "
                  f"sitasi terverifikasi: {', '.join(self.citations) or '-'}; "
                  f"grounding {'OK' if self.grounding_ok else 'PERLU DICEK'} {self.grounding_note}*"]
        return "\n".join(lines)


def check_grounding(answer: str, retrieved_codes: set, rag_hit: bool) -> tuple:
    """Verifikasi sitasi: wajib ada bila RAG berhasil, dan setiap kode harus berasal dari hasil pencarian."""
    cited = set(CITATION_RE.findall(answer))
    unknown = cited - retrieved_codes
    if unknown:
        return False, f"Sitasi tidak ada pada hasil pencarian: {sorted(unknown)}"
    if rag_hit and not cited:
        return False, "Jawaban berbasis dokumen tetapi tidak menyertakan sitasi sumber."
    return True, ""


def _short(obj: Any, limit: int = 450) -> str:
    s = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)
    return s if len(s) <= limit else s[:limit] + f"... [dipotong, total {len(s)} karakter]"


def _mcp_text(result) -> str:
    return "\n".join(getattr(c, "text", "") or "" for c in result.content).strip()


def _tool_schema(tool) -> dict:
    return getattr(tool, "input_schema", None) or getattr(tool, "inputSchema")


def _extract_plain_text(content: Any) -> str:
    """Ekstrak teks bersih dari format string atau daftar blok Gradio 6."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
        return "\n".join(parts)
    return str(content or "")


def _format_api_error(exc: Exception) -> str:
    """Ubah galat API/jaringan menjadi pesan ramah pengguna tanpa stack trace."""
    code = getattr(exc, "code", None)
    if code == 429 or "429" in str(exc) or "RESOURCE_EXHAUSTED" in str(exc):
        return ("Kuota / batas laju API Gemini (HTTP 429) sedang penuh. "
                "Tunggu beberapa detik lalu kirim ulang pertanyaan Anda.")
    if code in (401, 403) or "API_KEY_INVALID" in str(exc):
        return ("Kunci API Gemini tidak valid atau ditolak (HTTP 401/403). "
                "Periksa nilai GEMINI_API_KEY pada file .env.")
    if isinstance(exc, (asyncio.TimeoutError, TimeoutError)):
        return "Permintaan ke layanan AI melebihi batas waktu (timeout). Silakan coba lagi."
    return f"Terjadi gangguan layanan ({type(exc).__name__}): {exc}"


# --------------------------------------------------------------------------- #
# AGEN REACT
# --------------------------------------------------------------------------- #
class ReActAgent:
    def __init__(
        self,
        kb: Optional[KnowledgeBase] = None,
        max_steps: int = MAX_STEPS,
        api_key: Optional[str] = None,
        mcp_script: Path = MCP_SERVER_SCRIPT,
        llm_timeout: float = LLM_TIMEOUT_SECONDS,
        mcp_timeout: float = MCP_TIMEOUT_SECONDS,
        max_input_chars: int = MAX_INPUT_CHARS,
    ):
        key = (api_key if api_key is not None else (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "")).strip()
        if not key:
            raise RuntimeError("GEMINI_API_KEY belum diatur. Salin .env.example menjadi .env dan isi API key.")
        self.client = genai.Client(api_key=key)
        self.kb = kb or KnowledgeBase()
        self.max_steps = max_steps
        self.mcp_script = Path(mcp_script)
        self.llm_timeout = llm_timeout
        self.mcp_timeout = mcp_timeout
        self.max_input_chars = max_input_chars
        self.mcp: Optional[Client] = None
        self.mcp_available: bool = False
        self.mcp_error: str = ""
        self.declarations: list = [RAG_DECLARATION]
        self.mcp_tool_names: set = set()

    async def __aenter__(self):
        self.declarations = [RAG_DECLARATION]
        self.mcp_tool_names = set()
        if not self.mcp_script.is_file():
            self.mcp = None
            self.mcp_available = False
            self.mcp_error = f"Skrip server MCP tidak ditemukan: {self.mcp_script}"
            return self
        transport = PythonStdioTransport(self.mcp_script, python_cmd=sys.executable)
        self.mcp = Client(transport)
        try:
            await asyncio.wait_for(self.mcp.__aenter__(), timeout=self.mcp_timeout)
            tools = await asyncio.wait_for(self.mcp.list_tools(), timeout=self.mcp_timeout)
            for t in tools:
                self.mcp_tool_names.add(t.name)
                self.declarations.append(types.FunctionDeclaration(
                    name=t.name, description=t.description or "", parameters_json_schema=_tool_schema(t)))
            self.mcp_available = True
            self.mcp_error = ""
        except Exception as e:
            self.mcp_available = False
            self.mcp_error = f"Server MCP tidak dapat dihubungi ({type(e).__name__}: {e})"
            try:
                await self.mcp.__aexit__(None, None, None)
            except Exception:
                pass
            self.mcp = None
        return self

    async def __aexit__(self, *exc):
        if self.mcp is not None:
            try:
                await self.mcp.__aexit__(*exc)
            except Exception:
                pass
            self.mcp = None

    def _build_config(self, with_tools: bool = True) -> types.GenerateContentConfig:
        return types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.1,
            thinking_config=types.ThinkingConfig(include_thoughts=True),
            tools=[types.Tool(function_declarations=self.declarations)] if with_tools else None,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )

    def _build_contents(self, question: str, history: Optional[list] = None) -> list:
        contents = []
        if history:
            for msg in history[-16:]:
                role_raw = msg.get("role", "user") if isinstance(msg, dict) else "user"
                role = "model" if role_raw == "assistant" else "user"
                text = _extract_plain_text(msg.get("content", "") if isinstance(msg, dict) else msg).strip()
                if text:
                    contents.append(types.Content(role=role, parts=[types.Part(text=text)]))
        contents.append(types.Content(role="user", parts=[types.Part(text=question)]))
        return contents

    def _validate_question(self, question: str) -> Optional[str]:
        if not isinstance(question, str) or not question.strip():
            return "Pertanyaan tidak boleh kosong. Silakan ketik pertanyaan seputar SOP, kebijakan, polis, atau klaim Inhealth."
        if len(question) > self.max_input_chars:
            return (f"Pertanyaan terlalu panjang ({len(question):,} karakter; batas maksimal {self.max_input_chars:,} karakter). "
                    "Mohon ringkas pertanyaan Anda agar dapat diproses dengan akurat.")
        return None

    # -- panggilan LLM dengan retry untuk galat sementara (429/5xx) & timeout --
    async def _generate(self, contents, with_tools=True):
        cfg = self._build_config(with_tools=with_tools)
        delay = 1.5
        for attempt in range(4):
            try:
                return await asyncio.wait_for(
                    self.client.aio.models.generate_content(model=MODEL_NAME, contents=contents, config=cfg),
                    timeout=self.llm_timeout,
                )
            except genai_errors.APIError as e:
                if getattr(e, "code", None) in (429, 500, 503, 504) and attempt < 3:
                    await asyncio.sleep(delay)
                    delay *= 2
                    continue
                raise
            except (asyncio.TimeoutError, TimeoutError):
                if attempt < 1:
                    await asyncio.sleep(1.0)
                    continue
                raise

    # -- streaming token asli Gemini dengan retry sebelum token pertama --
    async def _generate_stream(self, contents, with_tools=True):
        cfg = self._build_config(with_tools=with_tools)
        delay = 1.5
        for attempt in range(4):
            yielded = False
            try:
                stream = await asyncio.wait_for(
                    self.client.aio.models.generate_content_stream(model=MODEL_NAME, contents=contents, config=cfg),
                    timeout=self.llm_timeout,
                )
                async for chunk in stream:
                    yielded = True
                    yield chunk
                return
            except genai_errors.APIError as e:
                if not yielded and getattr(e, "code", None) in (429, 500, 503, 504) and attempt < 3:
                    await asyncio.sleep(delay)
                    delay *= 2
                    continue
                raise
            except (asyncio.TimeoutError, TimeoutError):
                if not yielded and attempt < 1:
                    await asyncio.sleep(1.0)
                    continue
                raise

    # -- eksekusi satu alat; mengembalikan (payload untuk LLM, apakah_sukses) --
    async def _execute(self, name: str, args: dict) -> tuple:
        try:
            if name == RAG_TOOL:
                if not isinstance(args.get("query"), str) or not args["query"].strip():
                    return {"error": "Argumen 'query' wajib berupa teks tidak kosong."}, False
                out = await asyncio.wait_for(
                    asyncio.to_thread(self.kb.search, args["query"], args.get("top_k", TOP_K),
                                      args.get("checkpoint_stage")),
                    timeout=self.mcp_timeout,
                )
                return out, out.get("status") == "ok"
            if name in self.mcp_tool_names:
                if self.mcp is None or not self.mcp_available:
                    return {"error": self.mcp_error or "Server MCP tidak aktif/terputus."}, False
                res = await asyncio.wait_for(
                    self.mcp.call_tool(name, args, raise_on_error=False),
                    timeout=self.mcp_timeout,
                )
                text = _mcp_text(res)
                if res.is_error:
                    return {"error": text}, False
                try:
                    return json.loads(text), True
                except json.JSONDecodeError:
                    return {"result": text}, True
            if not self.mcp_available and self.mcp_error:
                return {"error": f"Alat '{name}' tidak dapat dijalankan karena {self.mcp_error}"}, False
            return {"error": f"Alat '{name}' tidak tersedia. Alat yang ada: {[RAG_TOOL, *sorted(self.mcp_tool_names)]}"}, False
        except (asyncio.TimeoutError, TimeoutError):
            return {"error": f"Timeout saat menjalankan alat '{name}' (melebihi {self.mcp_timeout:.0f} detik)."}, False
        except Exception as e:  # galat tak terduga (termasuk MCP mati / ChromaDB hilang) tidak mematikan agen
            return {"error": f"{type(e).__name__}: {e}"}, False

    @staticmethod
    def _init_tool_statuses() -> dict:
        return {
            name: {"status": "idle", "calls": 0, "last_message": "Belum dipanggil", "latency_ms": 0.0}
            for name in ALL_TOOL_NAMES
        }

    @staticmethod
    def _merge_chunks(store: dict, results: list) -> list:
        for h in results:
            key = (h.get("doc_code", ""), str(h.get("chunk_index", "")), h.get("text", "")[:80])
            prev = store.get(key)
            if prev is None or h.get("similarity", 0.0) > prev.get("similarity", 0.0):
                store[key] = dict(h)
        return sorted(store.values(), key=lambda x: x.get("similarity", 0.0), reverse=True)

    @staticmethod
    def _summarize_tool_payload(payload: dict) -> dict:
        if payload.get("status") == "ok":
            return {
                "status": "ok",
                "top_similarity": payload["top_similarity"],
                "citations": [h["citation"] + f" (sim={h['similarity']})" for h in payload["results"]],
            }
        return payload

    async def _run_tool_calls(self, step: int, calls: list, seen: set, tool_statuses: dict,
                              chunk_store: dict, retrieved_codes: set) -> tuple:
        """Eksekusi batch pemanggilan alat dengan anti-loop, tracking status, dan pelacakan sitasi."""
        responses = []
        events = []
        rag_called, rag_hit, mcp_ok, total_calls = False, False, 0, 0
        for fc in calls:
            args = dict(fc.args or {})
            sig = (fc.name, json.dumps(args, sort_keys=True, default=str))
            events.append(("action", TraceStep(step, "action", f"{fc.name}({_short(args, 300)})"), None))
            if sig in seen:
                payload, ok = {
                    "error": "Panggilan duplikat dengan argumen sama. Gunakan hasil sebelumnya "
                             "atau ubah argumen; jika data memang tidak ada, jawab tidak ditemukan."
                }, False
                events.append(("guard", TraceStep(step, "guard", "Panggilan duplikat diblokir (anti infinite-loop)."), None))
            else:
                seen.add(sig)
                total_calls += 1
                entry = tool_statuses.setdefault(
                    fc.name, {"status": "idle", "calls": 0, "last_message": "", "latency_ms": 0.0}
                )
                entry["status"] = "running"
                entry["calls"] += 1
                events.append(("tool_status", None, (fc.name, dict(entry))))
                t0 = time.perf_counter()
                payload, ok = await self._execute(fc.name, args)
                dt_ms = round((time.perf_counter() - t0) * 1000.0, 1)
                entry["latency_ms"] = dt_ms
                if fc.name == RAG_TOOL:
                    rag_called = True
                    if payload.get("status") == "ok":
                        rag_hit = True
                        retrieved_codes |= {h["doc_code"] for h in payload["results"]}
                        self._merge_chunks(chunk_store, payload["results"])
                        entry["status"] = "success"
                        entry["last_message"] = f"{len(payload['results'])} chunk (top sim={payload['top_similarity']})"
                    elif payload.get("status") == "no_relevant_documents":
                        entry["status"] = "no_relevant_documents"
                        entry["last_message"] = f"OOD/tidak relevan (top sim={payload.get('top_similarity', 0.0)})"
                    else:
                        entry["status"] = "error"
                        entry["last_message"] = _short(payload.get("error", "Gagal"), 120)
                else:
                    if ok:
                        mcp_ok += 1
                        entry["status"] = "success"
                        entry["last_message"] = f"OK ({dt_ms:.0f} ms)"
                    else:
                        entry["status"] = "error"
                        entry["last_message"] = _short(payload.get("error", "Gagal"), 120)
                events.append(("tool_status", None, (fc.name, dict(entry))))

            kind = "observation" if ok or payload.get("status") == "no_relevant_documents" else "error"
            summary = self._summarize_tool_payload(payload)
            events.append((kind, TraceStep(step, kind, _short(summary)), None))
            responses.append(types.Part.from_function_response(name=fc.name, response={"result": payload}))
        return responses, events, rag_called, rag_hit, mcp_ok, total_calls

    async def run(self, question: str, history: Optional[list] = None) -> AgentResult:
        tool_statuses = self._init_tool_statuses()
        validation_err = self._validate_question(question)
        if validation_err:
            return AgentResult(
                question=question or "",
                answer=validation_err,
                trace=[TraceStep(0, "guard", validation_err)],
                tool_statuses=tool_statuses,
                error=validation_err,
            )

        contents = self._build_contents(question, history=history)
        trace, seen, chunk_store = [], set(), {}
        retrieved_codes, rag_called, rag_hit = set(), False, False
        mcp_ok, total_calls, nudged, empties = 0, 0, False, 0
        answer, step = "", 0

        try:
            for step in range(1, self.max_steps + 1):
                resp = await self._generate(contents)
                cand = resp.candidates[0] if resp.candidates else None
                parts = list(cand.content.parts) if (cand and cand.content and cand.content.parts) else []
                if not parts:
                    empties += 1
                    trace.append(TraceStep(step, "guard", "Respons model kosong; meminta model melanjutkan."))
                    if empties > 2:
                        break
                    contents.append(types.Content(role="user", parts=[types.Part(text="Lanjutkan sesuai aturan.")]))
                    continue

                thoughts = " ".join(p.text for p in parts if getattr(p, "thought", False) and p.text).strip()
                texts = "".join(p.text for p in parts if p.text and not getattr(p, "thought", False)).strip()
                calls = [p.function_call for p in parts if p.function_call]

                if calls:
                    note = " ".join(x for x in (texts, thoughts) if x)
                    trace.append(TraceStep(step, "thought", _short(note, 600) if note else
                                           "(model langsung memanggil alat tanpa narasi)"))
                    contents.append(cand.content)
                    responses, events, rc, rh, mok, tc = await self._run_tool_calls(
                        step, calls, seen, tool_statuses, chunk_store, retrieved_codes
                    )
                    rag_called = rag_called or rc
                    rag_hit = rag_hit or rh
                    mcp_ok += mok
                    total_calls += tc
                    for _ev_type, tr_step, _extra in events:
                        if tr_step is not None:
                            trace.append(tr_step)
                    contents.append(types.Content(role="user", parts=responses))
                    continue

                if total_calls == 0 and not nudged:
                    nudged = True
                    trace.append(TraceStep(step, "guard", "Model menjawab tanpa memakai alat; diminta memakai alat."))
                    contents.append(cand.content)
                    contents.append(types.Content(role="user", parts=[types.Part(text=(
                        "Kamu belum memakai alat. Jawaban hanya boleh bersumber dari alat. "
                        "Panggil alat yang sesuai terlebih dahulu."))]))
                    continue
                answer = texts
                break
            else:
                answer = ""

            if not answer:
                trace.append(TraceStep(step, "guard", "Batas langkah tercapai; memaksa sintesis jawaban dari observasi."))
                contents.append(types.Content(role="user", parts=[types.Part(text=(
                    "Batas langkah tercapai. Susun jawaban final HANYA dari observasi yang sudah ada, "
                    "lengkap dengan sitasi. Jika tidak cukup, katakan informasi tidak ditemukan."))]))
                resp = await self._generate(contents, with_tools=False)
                answer = (resp.text or "").strip()

            if total_calls > 0 and rag_called and not rag_hit and mcp_ok == 0:
                trace.append(TraceStep(step, "guard", "Tidak ada dokumen relevan & tidak ada data operasional -> penolakan aman."))
                answer = REFUSAL_TEXT
            elif total_calls == 0:
                answer = REFUSAL_TEXT
                trace.append(TraceStep(step, "guard", "Tidak ada alat yang menghasilkan bukti -> penolakan aman."))

            ok, why = check_grounding(answer, retrieved_codes, rag_hit)
            if not ok:
                trace.append(TraceStep(step, "error", f"Verifikasi grounding gagal: {why} Meminta revisi."))
                contents.append(types.Content(role="model", parts=[types.Part(text=answer)]))
                contents.append(types.Content(role="user", parts=[types.Part(text=(
                    f"Revisi jawabanmu. Masalah: {why} Gunakan hanya sitasi dari hasil pencarian "
                    f"({sorted(retrieved_codes)}) dengan format [KODE | judul | chunk n]. Hapus klaim tanpa dukungan."))]))
                resp = await self._generate(contents, with_tools=False)
                answer = (resp.text or answer).strip()
                ok, why = check_grounding(answer, retrieved_codes, rag_hit)
                if not ok:
                    answer = f"⚠️ **[Peringatan Verifikasi Sitasi: {why}]**\n\n{answer}"

            trace.append(TraceStep(step, "final", "Jawaban disintesis dari observasi."))
            chunks_list = sorted(chunk_store.values(), key=lambda x: x.get("similarity", 0.0), reverse=True)
            return AgentResult(
                question=question, answer=answer, trace=trace, steps_used=step,
                tool_calls=total_calls, citations=sorted(set(CITATION_RE.findall(answer))),
                grounding_ok=ok, grounding_note=why,
                retrieved_chunks=chunks_list, tool_statuses=tool_statuses,
            )
        except Exception as e:
            err_msg = _format_api_error(e)
            trace.append(TraceStep(max(step, 1), "error", err_msg))
            chunks_list = sorted(chunk_store.values(), key=lambda x: x.get("similarity", 0.0), reverse=True)
            return AgentResult(
                question=question, answer=err_msg, trace=trace, steps_used=step,
                tool_calls=total_calls, retrieved_chunks=chunks_list,
                tool_statuses=tool_statuses, grounding_ok=False, grounding_note=err_msg, error=err_msg,
            )

    async def run_stream(self, question: str, history: Optional[list] = None,
                         cancel_event: Optional[asyncio.Event] = None):
        """Generator asinkron untuk UI: memancarkan jejak ReAct, status alat, dan token Gemini asli."""
        tool_statuses = self._init_tool_statuses()
        validation_err = self._validate_question(question)
        if validation_err:
            t_step = TraceStep(0, "guard", validation_err)
            yield {"type": "trace", "step": 0, "kind": "guard", "content": validation_err, "trace_step": t_step}
            yield {"type": "replace_answer", "answer": validation_err, "grounding_ok": False, "grounding_note": validation_err}
            yield {"type": "done", "result": AgentResult(
                question=question or "", answer=validation_err, trace=[t_step],
                tool_statuses=tool_statuses, grounding_ok=False, error=validation_err,
            )}
            return

        contents = self._build_contents(question, history=history)
        trace, seen, chunk_store = [], set(), {}
        retrieved_codes, rag_called, rag_hit = set(), False, False
        mcp_ok, total_calls, nudged, empties = 0, 0, False, 0
        answer, step = "", 0

        def _is_cancelled() -> bool:
            return cancel_event is not None and cancel_event.is_set()

        try:
            for step in range(1, self.max_steps + 1):
                if _is_cancelled():
                    break

                # Sebelum ada observasi alat, gunakan satu panggilan perencana agar jawaban tanpa alat tidak bocor.
                use_stream = (total_calls > 0 or nudged)
                parts, thoughts_buf, texts_buf, calls = [], [], [], []

                if not use_stream:
                    resp = await self._generate(contents, with_tools=True)
                    cand = resp.candidates[0] if resp.candidates else None
                    parts = list(cand.content.parts) if (cand and cand.content and cand.content.parts) else []
                    thoughts_buf = [p.text for p in parts if getattr(p, "thought", False) and p.text]
                    texts_buf = [p.text for p in parts if p.text and not getattr(p, "thought", False)]
                    calls = [p.function_call for p in parts if p.function_call]
                else:
                    async for chunk in self._generate_stream(contents, with_tools=True):
                        if _is_cancelled():
                            break
                        cand = chunk.candidates[0] if chunk.candidates else None
                        cparts = list(cand.content.parts) if (cand and cand.content and cand.content.parts) else []
                        for p in cparts:
                            parts.append(p)
                            if getattr(p, "thought", False) and p.text:
                                thoughts_buf.append(p.text)
                            elif p.function_call:
                                calls.append(p.function_call)
                            elif p.text:
                                texts_buf.append(p.text)
                                if not calls:
                                    yield {"type": "token", "delta": p.text, "answer": "".join(texts_buf)}

                if _is_cancelled():
                    break

                if not parts:
                    empties += 1
                    t_step = TraceStep(step, "guard", "Respons model kosong; meminta model melanjutkan.")
                    trace.append(t_step)
                    yield {"type": "trace", "step": step, "kind": "guard", "content": t_step.content, "trace_step": t_step}
                    if empties > 2:
                        break
                    contents.append(types.Content(role="user", parts=[types.Part(text="Lanjutkan sesuai aturan.")]))
                    continue

                thoughts = " ".join(thoughts_buf).strip()
                texts = "".join(texts_buf).strip()

                if calls:
                    note = " ".join(x for x in (texts, thoughts) if x)
                    t_thought = TraceStep(
                        step, "thought",
                        _short(note, 600) if note else "(model langsung memanggil alat tanpa narasi)",
                    )
                    trace.append(t_thought)
                    yield {"type": "trace", "step": step, "kind": "thought", "content": t_thought.content, "trace_step": t_thought}
                    contents.append(types.Content(role="model", parts=parts))

                    responses, events, rc, rh, mok, tc = await self._run_tool_calls(
                        step, calls, seen, tool_statuses, chunk_store, retrieved_codes
                    )
                    rag_called = rag_called or rc
                    rag_hit = rag_hit or rh
                    mcp_ok += mok
                    total_calls += tc
                    for ev_type, tr_step, extra in events:
                        if ev_type == "tool_status" and extra is not None:
                            t_name, t_state = extra
                            yield {"type": "tool_status", "tool": t_name, "state": t_state, "all_statuses": dict(tool_statuses)}
                        elif tr_step is not None:
                            trace.append(tr_step)
                            yield {"type": "trace", "step": step, "kind": tr_step.kind, "content": tr_step.content, "trace_step": tr_step}
                    if rc and rh:
                        chunks_list = sorted(chunk_store.values(), key=lambda x: x.get("similarity", 0.0), reverse=True)
                        yield {"type": "citations", "chunks": chunks_list}
                    contents.append(types.Content(role="user", parts=responses))
                    continue

                if total_calls == 0 and not nudged:
                    nudged = True
                    t_guard = TraceStep(step, "guard", "Model menjawab tanpa memakai alat; diminta memakai alat.")
                    trace.append(t_guard)
                    yield {"type": "trace", "step": step, "kind": "guard", "content": t_guard.content, "trace_step": t_guard}
                    contents.append(types.Content(role="model", parts=parts))
                    contents.append(types.Content(role="user", parts=[types.Part(text=(
                        "Kamu belum memakai alat. Jawaban hanya boleh bersumber dari alat. "
                        "Panggil alat yang sesuai terlebih dahulu."))]))
                    continue

                answer = texts
                break
            else:
                answer = ""

            if _is_cancelled():
                t_cancel = TraceStep(max(step, 1), "guard", "Proses dihentikan oleh pengguna.")
                trace.append(t_cancel)
                yield {"type": "trace", "step": t_cancel.step, "kind": "guard", "content": t_cancel.content, "trace_step": t_cancel}
                partial = answer.strip()
                final_txt = f"{partial}\n\n*(Proses dihentikan oleh pengguna)*" if partial else "Proses dihentikan oleh pengguna."
                chunks_list = sorted(chunk_store.values(), key=lambda x: x.get("similarity", 0.0), reverse=True)
                yield {"type": "replace_answer", "answer": final_txt, "grounding_ok": True, "grounding_note": "Dihentikan pengguna"}
                yield {"type": "done", "result": AgentResult(
                    question=question, answer=final_txt, trace=trace, steps_used=step,
                    tool_calls=total_calls, citations=sorted(set(CITATION_RE.findall(final_txt))),
                    retrieved_chunks=chunks_list, tool_statuses=tool_statuses, aborted=True,
                )}
                return

            if not answer:
                t_guard = TraceStep(step, "guard", "Batas langkah tercapai; memaksa sintesis jawaban dari observasi.")
                trace.append(t_guard)
                yield {"type": "trace", "step": step, "kind": "guard", "content": t_guard.content, "trace_step": t_guard}
                contents.append(types.Content(role="user", parts=[types.Part(text=(
                    "Batas langkah tercapai. Susun jawaban final HANYA dari observasi yang sudah ada, "
                    "lengkap dengan sitasi. Jika tidak cukup, katakan informasi tidak ditemukan."))]))
                buf = []
                async for chunk in self._generate_stream(contents, with_tools=False):
                    if _is_cancelled():
                        break
                    cand = chunk.candidates[0] if chunk.candidates else None
                    cparts = list(cand.content.parts) if (cand and cand.content and cand.content.parts) else []
                    for p in cparts:
                        if p.text and not getattr(p, "thought", False):
                            buf.append(p.text)
                            yield {"type": "token", "delta": p.text, "answer": "".join(buf)}
                answer = "".join(buf).strip()

            if total_calls > 0 and rag_called and not rag_hit and mcp_ok == 0:
                t_guard = TraceStep(step, "guard", "Tidak ada dokumen relevan & tidak ada data operasional -> penolakan aman.")
                trace.append(t_guard)
                yield {"type": "trace", "step": step, "kind": "guard", "content": t_guard.content, "trace_step": t_guard}
                answer = REFUSAL_TEXT
                yield {"type": "replace_answer", "answer": answer, "grounding_ok": True, "grounding_note": ""}
            elif total_calls == 0:
                t_guard = TraceStep(step, "guard", "Tidak ada alat yang menghasilkan bukti -> penolakan aman.")
                trace.append(t_guard)
                yield {"type": "trace", "step": step, "kind": "guard", "content": t_guard.content, "trace_step": t_guard}
                answer = REFUSAL_TEXT
                yield {"type": "replace_answer", "answer": answer, "grounding_ok": True, "grounding_note": ""}

            ok, why = check_grounding(answer, retrieved_codes, rag_hit)
            if not ok:
                t_err = TraceStep(step, "error", f"Verifikasi grounding gagal: {why} Meminta revisi.")
                trace.append(t_err)
                yield {"type": "trace", "step": step, "kind": "error", "content": t_err.content, "trace_step": t_err}
                contents.append(types.Content(role="model", parts=[types.Part(text=answer)]))
                contents.append(types.Content(role="user", parts=[types.Part(text=(
                    f"Revisi jawabanmu. Masalah: {why} Gunakan hanya sitasi dari hasil pencarian "
                    f"({sorted(retrieved_codes)}) dengan format [KODE | judul | chunk n]. Hapus klaim tanpa dukungan."))]))
                rev_buf = []
                async for chunk in self._generate_stream(contents, with_tools=False):
                    if _is_cancelled():
                        break
                    cand = chunk.candidates[0] if chunk.candidates else None
                    cparts = list(cand.content.parts) if (cand and cand.content and cand.content.parts) else []
                    for p in cparts:
                        if p.text and not getattr(p, "thought", False):
                            rev_buf.append(p.text)
                            yield {"type": "token", "delta": p.text, "answer": "".join(rev_buf)}
                revised = "".join(rev_buf).strip()
                if revised:
                    answer = revised
                ok, why = check_grounding(answer, retrieved_codes, rag_hit)
                if not ok:
                    answer = f"⚠️ **[Peringatan Verifikasi Sitasi: {why}]**\n\n{answer}"
                yield {"type": "replace_answer", "answer": answer, "grounding_ok": ok, "grounding_note": why}

            t_final = TraceStep(step, "final", "Jawaban disintesis dari observasi.")
            trace.append(t_final)
            yield {"type": "trace", "step": step, "kind": "final", "content": t_final.content, "trace_step": t_final}
            chunks_list = sorted(chunk_store.values(), key=lambda x: x.get("similarity", 0.0), reverse=True)
            yield {"type": "done", "result": AgentResult(
                question=question, answer=answer, trace=trace, steps_used=step,
                tool_calls=total_calls, citations=sorted(set(CITATION_RE.findall(answer))),
                grounding_ok=ok, grounding_note=why,
                retrieved_chunks=chunks_list, tool_statuses=tool_statuses,
            )}
        except Exception as e:
            err_msg = _format_api_error(e)
            t_err = TraceStep(max(step, 1), "error", err_msg)
            trace.append(t_err)
            yield {"type": "trace", "step": t_err.step, "kind": "error", "content": err_msg, "trace_step": t_err}
            yield {"type": "replace_answer", "answer": err_msg, "grounding_ok": False, "grounding_note": err_msg}
            chunks_list = sorted(chunk_store.values(), key=lambda x: x.get("similarity", 0.0), reverse=True)
            yield {"type": "done", "result": AgentResult(
                question=question, answer=err_msg, trace=trace, steps_used=step,
                tool_calls=total_calls, retrieved_chunks=chunks_list,
                tool_statuses=tool_statuses, grounding_ok=False, grounding_note=err_msg, error=err_msg,
            )}


# --------------------------------------------------------------------------- #
# SKENARIO UJI (untuk Laporan Transkrip Percakapan)
# --------------------------------------------------------------------------- #
SCENARIOS = [
    ("S1 - Multi-langkah (RAG + MCP): klaim rawat inap & aturan masa tunggu",
     "Klaim CLM-00002 atas polis POL-1002 nilainya Rp18 juta. Apakah polisnya sudah boleh diklaim? "
     "Jelaskan juga aturan masa tunggu menurut SOP validasi polis."),
    ("S2 - Hanya RAG: batas waktu SLA",
     "Berapa batas waktu penyelesaian klaim menurut kebijakan SLA Inhealth?"),
    ("S3 - Hanya MCP: status & SLA klaim",
     "Bagaimana status klaim CLM-00003 dan apakah sudah melewati batas SLA?"),
    ("S4 - Multi-alat MCP: verifikator & rute triase",
     "Klaim CLM-00004 berisiko tinggi. Siapa verifikator yang boleh menanganinya dan berapa biaya rute triase "
     "minimumnya jika fraud terbukti?"),
    ("S5 - Self-correction: format ID salah",
     "Tolong cek polis pol1001 apakah masih aktif dan berapa sisa plafonnya."),
    ("S6 - Data tidak ada (anti-halusinasi)",
     "Cek status klaim CLM-99999 dong."),
    ("S7 - Out-of-domain (penolakan aman)",
     "Bagaimana cara investasi saham crypto terbaik?"),
]


async def run_scenarios(agent: ReActAgent) -> Path:
    out_dir = BASE_DIR / "docs" / "transcripts"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"transkrip_{datetime.now():%Y%m%d_%H%M%S}.md"
    chunks = [f"# Transkrip Uji Agen ReAct ClaimWise AI\n\nModel: `{MODEL_NAME}` | Waktu: {datetime.now():%Y-%m-%d %H:%M}\n"]
    for title, q in SCENARIOS:
        print(f"\n=== {title} ===")
        try:
            res = await agent.run(q)
            md = res.to_markdown()
        except Exception as e:
            md = f"**Pertanyaan:** {q}\n\n**GAGAL:** {type(e).__name__}: {e}"
        print(md)
        chunks.append(f"\n## {title}\n\n{md}\n")
    path.write_text("\n".join(chunks), encoding="utf-8")
    print(f"\nTranskrip disimpan: {path}")
    return path


async def _main():
    for stream in (sys.stdout, sys.stderr):  # Windows/PowerShell: hindari UnicodeEncodeError
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="ClaimWise AI - Agen ReAct (LLM + RAG + MCP)")
    ap.add_argument("--query", help="Satu pertanyaan")
    ap.add_argument("--chat", action="store_true", help="Mode interaktif")
    ap.add_argument("--run-scenarios", action="store_true", help="Jalankan semua skenario uji")
    ap.add_argument("--list-collections", action="store_true", help="Tampilkan collection ChromaDB yang tersedia")
    args = ap.parse_args()
    if args.list_collections:
        import chromadb
        cl = chromadb.PersistentClient(path=str(CHROMA_DIR))
        for c in cl.list_collections():
            name = c if isinstance(c, str) else c.name
            print(f"{name}  ({cl.get_collection(name).count()} chunk)")
        return
    async with ReActAgent() as agent:
        if args.run_scenarios:
            await run_scenarios(agent)
        elif args.query:
            print((await agent.run(args.query)).to_markdown())
        elif args.chat:
            print("ClaimWise AI siap. Ketik 'exit' untuk keluar.")
            while True:
                q = input("\nAnda> ").strip()
                if q.lower() in ("exit", "quit", ""):
                    break
                print((await agent.run(q)).to_markdown())
        else:
            ap.print_help()


if __name__ == "__main__":
    asyncio.run(_main())
