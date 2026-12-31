"""Step 3.2: what an uploaded file must pass before anything parses it."""

import io
import time
import zipfile
from pathlib import Path

import pytest

from rag.ingestion.validation import Verdict, validate_upload

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "evals" / "corpus_synthetic" / "shop"
CONTENT_TYPES = '<?xml version="1.0"?><Types></Types>'
EXTERNAL = (
    '<?xml version="1.0"?><Relationships><Relationship Id="r1" '
    'Type="http://x/relationships/{kind}" Target="http://evil.example/t" '
    'TargetMode="External"/></Relationships>'
)


def docx(extra: dict[str, str] | None = None, base: bool = True) -> bytes:
    parts = {"[Content_Types].xml": CONTENT_TYPES, "word/document.xml": "<doc/>"} if base else {}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in (parts | (extra or {})).items():
            archive.writestr(name, content)
    return buffer.getvalue()


def pdf(body: bytes = b"", trailer: bytes = b"") -> bytes:
    return b"%PDF-1.7\n1 0 obj<<" + body + b">>endobj\ntrailer<<" + trailer + b">>\n%%EOF\n"


def codes(verdict: Verdict) -> list[str]:
    return [problem.code for problem in verdict.problems]


@pytest.mark.parametrize(
    "path",
    sorted(p for p in CORPUS.rglob("*") if p.suffix in {".docx", ".pdf", ".txt"}),
    ids=lambda p: p.name,
)
def test_every_synthetic_corpus_file_is_accepted(path: Path) -> None:
    verdict = validate_upload(path.name, None, path.read_bytes())
    assert verdict.outcome == "accepted", verdict.problems


@pytest.mark.parametrize(
    ("name", "mime", "code"),
    [
        ("a.exe", None, "unsupported_type"),
        ("noextension", None, "unsupported_type"),
        ("a.pdf", "image/png", "mime_mismatch"),
    ],
)
def test_wrong_requests_are_rejected_without_storing(name: str, mime: str, code: str) -> None:
    verdict = validate_upload(name, mime, pdf())
    assert (verdict.outcome, codes(verdict)) == ("rejected", [code])


def test_mime_parameters_and_octet_stream_are_fine() -> None:
    assert validate_upload("A.TXT", "text/plain; charset=utf-8", b"x").outcome == "accepted"
    assert validate_upload("a.pdf", "application/octet-stream", pdf()).outcome == "accepted"


@pytest.mark.parametrize(
    ("name", "data", "outcome", "code"),
    [
        ("a.txt", b"", "failed", "empty_file"),
        ("a.txt", b"  \n ", "failed", "empty_file"),
        ("a.txt", "سلام".encode("cp1256"), "failed", "encoding"),
        ("a.txt", b"ab\x00cd", "failed", "content_mismatch"),
        ("a.txt", b"%PDF-1.7", "failed", "content_mismatch"),
        ("a.pdf", b"hello", "failed", "content_mismatch"),
        ("a.pdf", b"%PDF-1.7\nhalf", "failed", "truncated_pdf"),
        ("a.pdf", pdf(trailer=b"/Encrypt 2 0 R"), "quarantined", "encrypted"),
        ("a.pdf", pdf(b"/S /JavaScript /JS (x)"), "quarantined", "active_content"),
        ("a.pdf", pdf(b"/S /J#61vaScript"), "quarantined", "active_content"),
        ("a.pdf", pdf(b"/Type /Filespec /EmbeddedFile 3 0 R"), "quarantined", "active_content"),
        ("a.docx", b"not a zip", "failed", "content_mismatch"),
        ("a.docx", b"\xd0\xcf\x11\xe0rest", "quarantined", "encrypted_or_legacy"),
        ("a.docx", b"PK\x03\x04garbage", "failed", "corrupt_file"),
        ("a.docx", docx({"a.txt": "x"}, base=False), "failed", "not_a_word_document"),
        ("a.docx", docx({"word/vbaProject.bin": "x"}), "quarantined", "macros"),
        ("a.docx", docx({"word/embeddings/o.bin": "x"}), "quarantined", "embedded_objects"),
        ("a.docx", docx({"word/activeX/a.xml": "<a/>"}), "quarantined", "embedded_objects"),
        ("a.docx", docx({"../evil.xml": "<a/>"}), "quarantined", "unsafe_path"),
        ("a.docx", docx({"word/x.xml": "<!DOCTYPE a><a/>"}), "quarantined", "xml_doctype"),
        ("a.docx", docx({"word/_rels/a.rels": "<broken"}), "failed", "corrupt_file"),
        (
            "a.docx",
            docx({"word/_rels/a.rels": EXTERNAL.format(kind="attachedTemplate")}),
            "quarantined",
            "external_content",
        ),
        (
            "a.docx",
            docx({"word/media/big.txt": "0" * (11 * 1024 * 1024)}),
            "quarantined",
            "decompression_bomb",
        ),
    ],
)
def test_bad_files_get_a_precise_report(name: str, data: bytes, outcome: str, code: str) -> None:
    verdict = validate_upload(name, None, data)
    assert (verdict.outcome, codes(verdict)) == (outcome, [code])
    assert verdict.problems[0].message


def test_ordinary_hyperlinks_and_utf16_text_are_accepted() -> None:
    linked = docx({"word/_rels/a.rels": EXTERNAL.format(kind="hyperlink")})
    assert validate_upload("a.docx", None, linked).outcome == "accepted"
    assert validate_upload("a.txt", None, "سلام".encode("utf-16")).outcome == "accepted"


def test_bytes_inside_pdf_streams_are_not_read_as_commands() -> None:
    body = b"/Length 9>>\nstream\n/JS junk\nendstream\n<<"
    assert validate_upload("a.pdf", None, pdf(body)).outcome == "accepted"


def test_the_word_stream_in_a_string_cannot_hide_a_command() -> None:
    body = b"/T (stream) /S /JavaScript /U (endstream)"
    assert validate_upload("a.pdf", None, pdf(body)).outcome == "quarantined"


def test_many_unclosed_streams_do_not_stall_the_check() -> None:
    data = pdf(b">>\nstream\n" * 200_000)
    started = time.monotonic()
    validate_upload("a.pdf", None, data)
    assert time.monotonic() - started < 5


def test_the_scanner_hook_can_quarantine() -> None:
    class Finds:
        def scan(self, data: bytes) -> str | None:
            return "test-signature"

    verdict = validate_upload("a.txt", None, b"x", Finds())
    assert (verdict.outcome, codes(verdict)) == ("quarantined", ["malware"])
