---
name: document-ingestion-quality
description: Rules for parsing, OCR, extraction quality gates, document states and review queue. Use when working on upload, parsers, OCR, canonical document artifacts, chunking inputs or admin document lifecycle.
---

# document-ingestion-quality

Spec: `v0 §7-9`, `RM §7-8`. State machine: `IMPLEMENTATION_PLAN.md` §4.1.

## Principles
- "Extract everything" is an objective, not a guarantee. Measure coverage; route doubt to humans.
- Original bytes are immutable (object storage). Every edit = new immutable revision; activation is atomic after full indexing + consistency check.
- No document may end silently: `active`, `review_required`, `failed`, `quarantined`, or another explicit state. An empty or suspicious parse never becomes active.

## Checks to implement and test
- File: extension + MIME + magic bytes, size/page limits, archive bombs, macros, encrypted files, malware hook, SHA-256 dedup.
- Per page: text density (digital vs scan routing), empty pages, garbling/replacement-character ratio, reading-order anomalies, truncation.
- Tables: row/column counts, merged cells, header repetition, RTL column order, numeric alignment, footnotes.
- OCR: keep page image + confidence; low confidence -> `review_required`.
- Canonical `DocumentArtifact`: nodes with page, heading path, bbox/offsets, original + normalized text, parser/normalizer versions, warnings.

## Always test with fixtures
Multi-column PDF, RTL tables, nested headings, mixed Persian/English, scanned page, corrupted file, near-empty file. Fixtures are synthetic/anonymised; real customer documents are never committed.
