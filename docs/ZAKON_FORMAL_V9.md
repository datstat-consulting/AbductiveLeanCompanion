# Corrected Zakon formal comparison suite (v9)

The earlier Zakon-derived 2,353-line suite was a corpus-ingestion and bridge-family classification result. It was not a theorem-proving benchmark because the extracted PDF lines were not formal Lean or Isabelle goals.

v9 fixes that experimental problem by adding a separate formal suite:

- `generated/zakon_formal_v9/ZakonFormal_ALC.lean`
- `generated/zakon_formal_v9/ZakonFormal_Aesop.lean`
- `generated/zakon_formal_v9/ZakonFormalV9_Isabelle.thy`
- `generated/zakon_formal_v9/zakon_formal_cases_v9.json`
- `generated/zakon_formal_v9/formal_zakon_comparison_v9.md`

## Results

| System | Items | Success | Wall time | Notes |
|---|---:|---:|---:|---|
| ALC in-process strategy selection | 100 | 100 | 0.026008 s | Python ranking over states |
| ALC-generated Lean batch | 100 | 100 | 2.54 s | Lean accepts generated proofs |
| Lean/Aesop batch | 100 | 68 | 17.41 s | default Aesop; 32 failures |
| Isabelle/HOL auto batch | 100 | 100 | 4.33 s | uploaded Isabelle2011-1 bundle |

## Interpretation

The 100-item suite is a formalized Zakon-style proof-pattern suite: each item is an actual Lean theorem statement, and each ALC proof in the ALC batch is checked by Lean. The Isabelle file contains analogous HOL statements checked by Isabelle/HOL `auto`.

The 2,353 extracted Zakon candidates remain useful as corpus data for mining theorem families and constructing future formal goals. They are not counted as proved theorems.
