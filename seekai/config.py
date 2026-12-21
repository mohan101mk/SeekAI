"""
Pipeline configuration. Every v2 feature is a switch so the eval harness can ablate it.

Presets:
  legacy  the original pipeline (basic parser, 512-token chunks, dense top-3, free-text answer)
  v2      everything on
Override any field from the CLI with --set field=value (see eval.py).
"""

from dataclasses import asdict, dataclass, fields, replace

MAX_DOCUMENT_CHARS = 3_000_000
MAX_DOCUMENT_PAGES = 500


@dataclass(frozen=True)
class PipelineConfig:
    name: str = "v2"
    # ingestion
    parser: str = "layout"        # basic (SimpleDirectoryReader) | layout (pdfplumber lines, margins, tables, OCR)
    ocr: str = "auto"             # off | auto (re-read pages whose text layer is unreadable) | force
    chunker: str = "section"      # sentence (512/64 tokens) | section (clause-aware, with section headers)
    chunk_tokens: int = 350
    # retrieval
    retrieval: str = "hybrid"     # dense | hybrid (dense + BM25, reciprocal rank fusion)
    top_k: int = 4
    similarity_cutoff: float = 0.4
    router: bool = True           # numeric/table questions get table-aware, wider retrieval
    # generation and trust
    generation: str = "claims"    # text (free-form) | claims (JSON claims citing chunk ids + quotes)
    verify: bool = True           # drop claims whose quote/numbers are not in the cited chunk
    # second-stage check by a separate model: is each verified claim what the passage says, about
    # the thing asked? "off" or a Groq model id
    critic: str = "openai/gpt-oss-safeguard-20b"
    abstain: str = "calibrated"   # none | cutoff (similarity cut-off only) | calibrated (gate + confidence threshold)
    abstain_threshold: float = 0.5
    # robustness testing only: corrupt this fraction of characters after parsing (simulated bad OCR)
    noise: float = 0.0

    def as_dict(self) -> dict:
        return asdict(self)

    def with_overrides(self, pairs: list) -> "PipelineConfig":
        types = {f.name: f.type for f in fields(self)}
        changes = {}
        for pair in pairs or []:
            key, _, raw = pair.partition("=")
            if key not in types:
                raise ValueError(f"unknown config field {key!r}; choose from {sorted(types)}")
            t = types[key]
            if t in (bool, "bool"):
                val = raw.lower() in ("1", "true", "yes", "on")
            elif t in (int, "int"):
                val = int(raw)
            elif t in (float, "float"):
                val = float(raw)
            else:
                val = raw
            changes[key] = val
        return replace(self, **changes)


LEGACY = PipelineConfig(
    name="legacy", parser="basic", ocr="off", chunker="sentence", chunk_tokens=512, retrieval="dense",
    top_k=3, router=False, generation="text", verify=False, abstain="cutoff", critic="off",
)
V2 = PipelineConfig()

PRESETS = {"legacy": LEGACY, "v2": V2}
