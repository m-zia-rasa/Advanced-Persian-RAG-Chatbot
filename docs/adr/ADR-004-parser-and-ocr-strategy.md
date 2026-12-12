# ADR-004: Parser and OCR strategy (benchmark-decided, licence-constrained)
Status: proposed (decision at step 3.8)
Date: 2026-12-10
Context: DOCX, digital PDF and TXT are V1; scanned PDF/OCR is sequenced last (D-008). Our own fixtures already show PDF text-layer defects (lam-alef swap, glued digits — LEARNINGS L-001). PyMuPDF is AGPL-3.0 (D-024).
Options considered:
- DOCX: python-docx vs Docling.
- Digital PDF: pypdfium2, pdfminer.six/pdfplumber (permissive); PyMuPDF (AGPL; benchmark only); Docling.
- OCR: PaddleOCR PP-OCRv5 / PaddleOCR-VL / PP-OCRv6 (Persian support unproven), other engines to be searched.
Decision (interim): all parsers sit behind a `Parser` interface; the default must be a permissive-licence extractor chosen by the step 3.6/3.8 benchmark on the synthetic PDFs and the owner's real PDFs, with a garbling detector and OCR/review fallback. No decision on OCR engine until it is measured on scanned samples (none exist yet).
Evidence: `docs/research/candidates-2026-12.md` §1 #1, #10, #11; LEARNINGS L-001.
Consequences: Quality gate (3.9) needs Persian-specific garbling checks; scanned-sample collection becomes a human task (3.8).
Revisit trigger: benchmark results; any licence change.
