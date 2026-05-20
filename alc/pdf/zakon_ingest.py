from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from dataclasses import dataclass, asdict
from pathlib import Path

THEOREM_RE = re.compile(r"\b(Theorem|Lemma|Proposition|Corollary|Definition)\s+(\d+(?:\.\d+)*)?", re.IGNORECASE)
CHAPTER_RE = re.compile(r"^Chapter\s+(\d+)\.?\s*(.*)$", re.IGNORECASE | re.MULTILINE)
SECTION_RE = re.compile(r"^(?:§+\s*)?([0-9]+(?:[–\-][0-9]+)?\.?|[0-9]+\.)\s+([^\n]{3,120})$", re.MULTILINE)

@dataclass(frozen=True)
class PdfInfo:
    title: str
    path: str
    sha256: str
    pages: int
    extracted_chars: int

@dataclass(frozen=True)
class CandidateStatement:
    kind: str
    number: str | None
    page: int
    line: int
    heading: str
    excerpt: str
    suggested_domain: str
    suggested_bridge: str

KEYWORDS = [
    ("compact", "topology/compactness", "compactness bridge"),
    ("uniformly continuous", "metric/topology", "uniform-continuity-on-compact bridge"),
    ("cauchy", "analysis/sequences", "cauchy/completeness bridge"),
    ("convergent", "analysis/sequences", "limit bridge"),
    ("limit", "analysis/topology", "tendsto/limit bridge"),
    ("continuous", "analysis/topology", "continuity/tendsto bridge"),
    ("differentiable", "calculus", "derivative/continuity bridge"),
    ("derivative", "calculus", "derivative bridge"),
    ("measurable", "measure", "measurability closure bridge"),
    ("integral", "integration", "integral linearity/convergence bridge"),
    ("measure", "measure", "measure-theory bridge"),
    ("open", "topology", "open/closed set bridge"),
    ("closed", "topology", "closed-set bridge"),
    ("bounded", "order/metric", "boundedness bridge"),
    ("monotone", "order/analysis", "monotone convergence bridge"),
]

def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def _run_pdftotext(pdf: Path, out_txt: Path) -> None:
    out_txt.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdftotext", "-layout", str(pdf), str(out_txt)], check=True)

def _page_count(pdf: Path) -> int:
    try:
        import pypdf
        return len(pypdf.PdfReader(str(pdf)).pages)
    except Exception:
        # Fallback: pdftotext uses form feeds between pages.
        tmp = pdf.with_suffix(".tmp.txt")
        _run_pdftotext(pdf, tmp)
        return tmp.read_text(errors="ignore").count("\f") + 1

def _domain_bridge(text: str) -> tuple[str, str]:
    low = text.lower()
    for kw, domain, bridge in KEYWORDS:
        if kw in low:
            return domain, bridge
    return "general", "local proof-state bridge"

def extract_candidates(text: str, max_excerpt_words: int = 18) -> list[CandidateStatement]:
    pages = text.split("\f")
    out: list[CandidateStatement] = []
    for pageno, page in enumerate(pages, 1):
        lines = [ln.strip() for ln in page.splitlines()]
        for i, ln in enumerate(lines, 1):
            m = THEOREM_RE.search(ln)
            if not m:
                continue
            # Join a little context without producing a long transcription.
            context = " ".join(x for x in lines[i-1:i+4] if x)
            words = context.split()
            excerpt = " ".join(words[:max_excerpt_words])
            domain, bridge = _domain_bridge(context)
            out.append(CandidateStatement(
                kind=m.group(1).title(),
                number=m.group(2),
                page=pageno,
                line=i,
                heading=ln[:160],
                excerpt=excerpt,
                suggested_domain=domain,
                suggested_bridge=bridge,
            ))
    return out

def ingest_pdf(pdf: Path, title: str, out_dir: Path, include_text: bool = False) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    txt_path = out_dir / (pdf.stem + ".txt")
    _run_pdftotext(pdf, txt_path)
    text = txt_path.read_text(encoding="utf-8", errors="replace")
    if not include_text:
        # Keep the full extraction available for local processing only if requested.
        txt_path.unlink(missing_ok=True)
    info = PdfInfo(title=title, path=str(pdf), sha256=_sha256(pdf), pages=_page_count(pdf), extracted_chars=len(text))
    candidates = extract_candidates(text)
    chapters = [m.groups() for m in CHAPTER_RE.finditer(text)]
    result = {
        "info": asdict(info),
        "chapters_detected": [{"number": n, "title": t.strip()} for n, t in chapters],
        "candidate_count": len(candidates),
        "candidates": [asdict(c) for c in candidates],
        "copyright_note": "This is a derived index, not a full transcription. Full extracted text is intentionally excluded unless --include-text is passed by the local user.",
    }
    (out_dir / (pdf.stem + ".index.json")).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result

def markdown_report(results: list[dict]) -> str:
    lines = ["# Zakon PDF ingestion report", "", "This report records full local PDF extraction into derived indexes. It does not redistribute full book text.", ""]
    for r in results:
        info = r["info"]
        lines += [f"## {info['title']}", "", f"- Pages: {info['pages']}", f"- Extracted characters: {info['extracted_chars']}", f"- SHA-256: `{info['sha256']}`", f"- Candidate theorem/definition lines: {r['candidate_count']}", ""]
        if r["chapters_detected"]:
            lines.append("Detected chapters:")
            for ch in r["chapters_detected"][:20]:
                title = ch['title'] or '(untitled)'
                lines.append(f"- Chapter {ch['number']}: {title}")
            lines.append("")
        lines += ["Top derived candidates:", "", "| Page | Kind | Heading | Suggested bridge |", "|---:|---|---|---|"]
        for c in r["candidates"][:40]:
            heading = c["heading"].replace("|", "\\|")
            lines.append(f"| {c['page']} | {c['kind']} | {heading} | {c['suggested_bridge']} |")
        lines.append("")
    return "\n".join(lines)

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="append", nargs=2, metavar=("TITLE", "PATH"), required=True)
    ap.add_argument("--out-dir", type=Path, default=Path("generated/zakon_ingest"))
    ap.add_argument("--report", type=Path, default=Path("generated/zakon_pdf_ingestion_report_v7.md"))
    ap.add_argument("--include-text", action="store_true", help="write full pdftotext output locally; do not use for redistributable packages unless licensing permits")
    args = ap.parse_args()
    results = []
    for title, path in args.pdf:
        results.append(ingest_pdf(Path(path), title, args.out_dir, include_text=args.include_text))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(markdown_report(results), encoding="utf-8")
    print(args.report)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
