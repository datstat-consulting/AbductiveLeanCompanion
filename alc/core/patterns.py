from __future__ import annotations

import re


def normalize_spaces(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def strip_outer_parens(s: str) -> str:
    s = s.strip()
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        ok = True
        for i, ch in enumerate(s):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and i != len(s) - 1:
                    ok = False
                    break
        if ok:
            s = s[1:-1].strip()
        else:
            break
    return s


def split_top_level(src: str, sep: str) -> list[str]:
    out: list[str] = []
    depth = 0
    start = 0
    i = 0
    while i < len(src):
        ch = src[i]
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif depth == 0 and src.startswith(sep, i):
            out.append(src[start:i].strip())
            i += len(sep)
            start = i
            continue
        i += 1
    out.append(src[start:].strip())
    return [x for x in out if x]


def split_conjunction(src: str) -> list[str]:
    return split_top_level(strip_outer_parens(src), "∧")


def split_leq(src: str) -> tuple[str, str] | None:
    parts = split_top_level(src, "≤")
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return None


def split_eq(src: str) -> tuple[str, str] | None:
    parts = split_top_level(src, "=")
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return None
