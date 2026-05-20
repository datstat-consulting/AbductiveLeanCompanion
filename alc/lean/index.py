from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import re
from collections import Counter

_DECL_RE = re.compile(r"^\s*(?:(?:private|protected|noncomputable|unsafe)\s+)*(theorem|lemma|def|abbrev|instance)\s+([A-Za-z0-9_'.]+)\b(.*)$")
_NAMESPACE_RE = re.compile(r"^\s*namespace\s+([A-Za-z0-9_'.]+)\b")
_END_RE = re.compile(r"^\s*end(?:\s+([A-Za-z0-9_'.]+))?\s*$")
_ATTR_RE = re.compile(r"^\s*@\[([^\]]+)\]")


@dataclass(frozen=True)
class Declaration:
    kind: str
    name: str
    full_name: str
    signature: str
    file: str
    line: int
    namespace: str = ""
    attributes: tuple[str, ...] = ()

    def haystack(self) -> str:
        return f"{self.full_name} {self.signature} {' '.join(self.attributes)}".lower()

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "name": self.name,
            "full_name": self.full_name,
            "signature": self.signature,
            "file": self.file,
            "line": self.line,
            "namespace": self.namespace,
            "attributes": list(self.attributes),
        }

    @classmethod
    def from_dict(cls, d: dict[str, object]) -> "Declaration":
        return cls(
            kind=str(d["kind"]),
            name=str(d["name"]),
            full_name=str(d["full_name"]),
            signature=str(d["signature"]),
            file=str(d["file"]),
            line=int(d["line"]),
            namespace=str(d.get("namespace", "")),
            attributes=tuple(str(x) for x in d.get("attributes", [])),
        )


@dataclass
class TheoremIndex:
    declarations: list[Declaration]

    @classmethod
    def scan(cls, root: str | Path, *, max_files: int | None = None) -> "TheoremIndex":
        """Scan Lean source files for rough declaration metadata.

        This is deliberately a *source index*, not a trusted parser. It is good enough
        for suggesting likely bridge lemmas before Lean verifies the final code.
        """
        root = Path(root)
        files = sorted(root.rglob("*.lean"))
        if max_files is not None:
            files = files[:max_files]
        decls: list[Declaration] = []
        for path in files:
            decls.extend(_scan_file(path, root))
        return cls(decls)

    def save_jsonl(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            for d in self.declarations:
                f.write(json.dumps(d.to_dict(), ensure_ascii=False) + "\n")

    @classmethod
    def load_jsonl(cls, path: str | Path) -> "TheoremIndex":
        decls: list[Declaration] = []
        with Path(path).open("r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    decls.append(Declaration.from_dict(json.loads(line)))
        return cls(decls)

    def search(self, query: str, *, limit: int = 20, require_kind: tuple[str, ...] | None = None) -> list[tuple[float, Declaration]]:
        tokens = [_normalize_token(t) for t in re.split(r"\s+", query) if t.strip()]
        tokens = [t for t in tokens if t]
        if not tokens:
            return []
        out: list[tuple[float, Declaration]] = []
        for d in self.declarations:
            if require_kind and d.kind not in require_kind:
                continue
            h = d.haystack()
            name = d.full_name.lower()
            sig = d.signature.lower()
            score = 0.0
            for t in tokens:
                if t in name:
                    score += 4.0
                if t in sig:
                    score += 2.0
                if f" {t} " in f" {h} ":
                    score += 1.0
            if "simp" in d.attributes:
                score += 0.25
            if score:
                out.append((score, d))
        out.sort(key=lambda x: (-x[0], len(x[1].full_name), x[1].full_name))
        return out[:limit]

    def stats(self) -> dict[str, object]:
        kinds = Counter(d.kind for d in self.declarations)
        attrs = Counter(a for d in self.declarations for a in d.attributes)
        return {
            "declarations": len(self.declarations),
            "kinds": dict(kinds),
            "top_attributes": dict(attrs.most_common(20)),
        }


def _normalize_token(t: str) -> str:
    return t.strip().lower().strip("`(){}[],:;.")


def _scan_file(path: Path, root: Path) -> list[Declaration]:
    rel = str(path.relative_to(root))
    decls: list[Declaration] = []
    namespace_stack: list[str] = []
    pending_attrs: list[str] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return []

    i = 0
    while i < len(lines):
        line = lines[i]
        am = _ATTR_RE.match(line)
        if am:
            pending_attrs.extend(_parse_attrs(am.group(1)))
            i += 1
            continue
        nm = _NAMESPACE_RE.match(line)
        if nm:
            namespace_stack.append(nm.group(1))
            i += 1
            continue
        em = _END_RE.match(line)
        if em and namespace_stack:
            if em.group(1):
                # Lean permits `end Foo`; pop one level. We avoid being clever.
                namespace_stack.pop()
            else:
                namespace_stack.pop()
            i += 1
            continue
        dm = _DECL_RE.match(line)
        if dm:
            kind, name, rest = dm.group(1), dm.group(2), dm.group(3).strip()
            sig_parts = [rest]
            j = i + 1
            # Grab a few continuation lines until a proof/body marker or next declaration.
            while j < len(lines) and j < i + 10:
                nxt = lines[j].rstrip()
                if _DECL_RE.match(nxt) or _NAMESPACE_RE.match(nxt) or _END_RE.match(nxt):
                    break
                stripped = nxt.strip()
                if stripped.startswith("| "):
                    sig_parts.append(stripped)
                    j += 1
                    continue
                sig_parts.append(stripped)
                if " :=" in stripped or stripped == ":=" or stripped.startswith("where") or stripped.startswith("by"):
                    break
                j += 1
            ns = ".".join(namespace_stack)
            full = f"{ns}.{name}" if ns and not name.startswith(ns + ".") else name
            sig = _clean_signature(" ".join(p for p in sig_parts if p))
            decls.append(Declaration(kind, name, full, sig, rel, i + 1, ns, tuple(dict.fromkeys(pending_attrs))))
            pending_attrs.clear()
            i = j
            continue
        if line.strip() and not line.strip().startswith("--"):
            pending_attrs.clear()
        i += 1
    return decls


def _parse_attrs(src: str) -> list[str]:
    attrs: list[str] = []
    for part in src.split(','):
        token = part.strip().split()[0] if part.strip() else ""
        if token:
            attrs.append(token)
    return attrs


def _clean_signature(src: str) -> str:
    src = re.sub(r"\s+", " ", src).strip()
    # Keep the theorem statement, not a huge proof line.
    for marker in (" := by", " :=", " where"):
        if marker in src:
            src = src.split(marker)[0].strip()
    return src
