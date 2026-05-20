# Zakon PDF ingestion in v7

v7 adds a local PDF ingestion pipeline:

```bash
PYTHONPATH=. python -m alc.pdf.zakon_ingest \
  --pdf 'Zakon Mathematical Analysis I' /mnt/data/zakon_analysis_I.pdf \
  --pdf 'Zakon Mathematical Analysis II' /mnt/data/zakon_analysis_II.pdf \
  --out-dir generated/zakon_ingest \
  --report generated/zakon_pdf_ingestion_report_v7.md
```

The ingester performs local `pdftotext -layout` extraction, computes SHA-256 hashes, counts pages, detects theorem-like / definition-like lines, and assigns rough strategy-family labels.

The redistributable package intentionally stores derived indexes and short candidate headings, not complete full-book transcriptions. Full extracted text can be produced locally with `--include-text` when licensing and use context permit.

## Current ingestion results

| Source | Pages | Extracted characters | Candidate lines |
|---|---:|---:|---:|
| Zakon Analysis I | 365 | 997,212 | 950 |
| Zakon Analysis II | 436 | 1,009,859 | 1,403 |

Report: `generated/zakon_pdf_ingestion_report_v7.md`.
