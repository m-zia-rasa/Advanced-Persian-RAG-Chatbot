"""Checks on an uploaded file before anything parses it (step 3.2).

Nothing is executed or rendered: only bytes, ZIP directory entries and XML are read. The checks
for active content are a filter, not a guarantee; parsers must never run embedded code either.
"""

import io
import re
import zipfile
import zlib
from dataclasses import dataclass
from typing import Literal, Protocol
from xml.etree import ElementTree

from rag.core.enums import SourceType

_OCTET = "application/octet-stream"
_DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
_MIME = {
    SourceType.DOCX: _DOCX_MIME,
    SourceType.PDF: "application/pdf",
    SourceType.TXT: "text/plain",
}
_OLE_MAGIC = b"\xd0\xcf\x11\xe0"  # old Office files and password-protected DOCX
_ZIP_MAGIC = b"PK\x03\x04"
_PDF_MAGIC = b"%PDF-"

MAX_ZIP_PARTS = 2000
MAX_UNPACKED_BYTES = 200 * 1024 * 1024
MAX_UNPACK_RATIO = 100
_RATIO_FROM = 10 * 1024 * 1024  # small archives may legitimately compress very well


@dataclass(frozen=True)
class Problem:
    code: str
    message: str


@dataclass(frozen=True)
class Verdict:
    # accepted: may be parsed. failed: broken file. quarantined: suspicious, needs a person.
    # rejected: not a supported type or a wrong request; nothing is stored.
    outcome: Literal["accepted", "failed", "quarantined", "rejected"]
    source_type: SourceType | None = None
    mime_type: str | None = None
    problems: tuple[Problem, ...] = ()
    notes: tuple[Problem, ...] = ()  # limits of what was checked


class Scanner(Protocol):
    """Malware scanning hook. None is configured by default."""

    def scan(self, data: bytes) -> str | None:
        """Return a finding, or None when nothing was found."""


class _Refused(Exception):
    def __init__(self, outcome: Literal["failed", "quarantined"], code: str, message: str) -> None:
        super().__init__(message)
        self.outcome = outcome
        self.problem = Problem(code, message)


def validate_upload(
    file_name: str, declared_mime: str | None, data: bytes, scanner: Scanner | None = None
) -> Verdict:
    extension = file_name.rpartition(".")[2].lower() if "." in file_name else ""
    if extension not in set(SourceType):
        return _rejected("unsupported_type", "only .docx, .pdf and .txt files are supported")
    source_type = SourceType(extension)
    mime = _MIME[source_type]
    declared = (declared_mime or "").partition(";")[0].strip().lower()
    if declared not in {"", _OCTET, mime}:
        return _rejected("mime_mismatch", f"a .{extension} file must be sent as {mime}")

    notes: list[Problem] = []
    try:
        if not data:
            raise _Refused("failed", "empty_file", "the file is empty")
        if scanner is not None and (finding := scanner.scan(data)):
            raise _Refused("quarantined", "malware", f"the malware scanner reported: {finding}")
        if source_type is SourceType.PDF:
            _check_pdf(data, notes)
        elif source_type is SourceType.DOCX:
            _check_docx(data)
        else:
            _check_text(data)
    except _Refused as refused:
        return Verdict(refused.outcome, source_type, mime, (refused.problem,), tuple(notes))
    return Verdict("accepted", source_type, mime, notes=tuple(notes))


def _rejected(code: str, message: str) -> Verdict:
    return Verdict("rejected", problems=(Problem(code, message),))


def _without_streams(data: bytes) -> bytes:
    """Drop binary stream bodies so that random bytes are not read as PDF names. Linear time."""
    kept: list[bytes] = []
    position = search = 0
    while (start := data.find(b"stream", search)) >= 0:
        search = start + 6
        opens = data[search : search + 1] in (b"\r", b"\n")
        if not (opens and data[max(0, start - 8) : start].rstrip().endswith(b">>")):
            continue
        end = data.find(b"endstream", search)
        if end < 0:
            break
        kept.append(data[position:search])
        position = end
        search = end + 9
    kept.append(data[position:])
    return b"".join(kept)


def _check_pdf(data: bytes, notes: list[Problem]) -> None:
    if not data.startswith(_PDF_MAGIC):
        raise _Refused("failed", "content_mismatch", "the content is not a PDF")
    if b"%%EOF" not in data[-2048:]:
        raise _Refused("failed", "truncated_pdf", "the PDF is incomplete (no end marker)")
    structure = re.sub(
        rb"#([0-9A-Fa-f]{2})", lambda m: bytes([int(m[1], 16)]), _without_streams(data)
    )
    if re.search(rb"/Encrypt(?![A-Za-z0-9])", structure):
        raise _Refused("quarantined", "encrypted", "the PDF is encrypted or password protected")
    active = re.search(
        rb"/(JavaScript|JS|Launch|EmbeddedFiles?|RichMedia|XFA)(?![A-Za-z0-9])", structure
    )
    if active:
        name = active[1].decode("ascii")
        raise _Refused("quarantined", "active_content", f"the PDF contains active content: {name}")
    if b"/ObjStm" in structure:
        notes.append(Problem("compressed_objects", "compressed PDF objects were not inspected"))
    notes.append(Problem("page_limit_pending", "the page limit is checked by the PDF parser"))


def _check_docx(data: bytes) -> None:
    if data.startswith(_OLE_MAGIC):
        raise _Refused(
            "quarantined", "encrypted_or_legacy", "password-protected or old-format Word file"
        )
    if not data.startswith(_ZIP_MAGIC):
        raise _Refused("failed", "content_mismatch", "the content is not a Word document")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            _check_archive(archive, len(data))
    except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError) as error:
        raise _Refused("failed", "corrupt_file", "the Word file is damaged") from error


def _check_archive(archive: zipfile.ZipFile, packed_size: int) -> None:
    entries = archive.infolist()
    if len(entries) > MAX_ZIP_PARTS:
        raise _Refused("quarantined", "too_many_parts", "the file has too many internal parts")
    unpacked = sum(entry.file_size for entry in entries)
    if unpacked > MAX_UNPACKED_BYTES or (
        unpacked > _RATIO_FROM and unpacked > packed_size * MAX_UNPACK_RATIO
    ):
        raise _Refused("quarantined", "decompression_bomb", "the file unpacks to too much data")
    names = set()
    for entry in entries:
        name = entry.filename
        lower = name.lower()
        names.add(name)
        if name.startswith("/") or "\\" in name or ".." in name.split("/"):
            raise _Refused("quarantined", "unsafe_path", "an internal file path is unsafe")
        if entry.flag_bits & 0x1:
            raise _Refused("quarantined", "encrypted", "the file has encrypted parts")
        if lower.endswith("vbaproject.bin"):
            raise _Refused("quarantined", "macros", "the document contains macros")
        if lower.startswith("word/activex/") or (
            lower.startswith("word/embeddings/") and lower.endswith(".bin")
        ):
            raise _Refused("quarantined", "embedded_objects", "the document embeds objects")
        content = archive.read(entry)  # verifies size and CRC
        if lower.endswith((".xml", ".rels")):
            _check_xml(lower, content)
    if not {"[Content_Types].xml", "word/document.xml"} <= names:
        raise _Refused("failed", "not_a_word_document", "the archive is not a Word document")


def _check_xml(name: str, content: bytes) -> None:
    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
        content = content.decode("utf-16", errors="replace").encode("utf-8")
        content = content.replace(b'encoding="UTF-16"', b'encoding="UTF-8"')
    if b"<!DOCTYPE" in content:
        raise _Refused("quarantined", "xml_doctype", "an internal XML file declares a DOCTYPE")
    if name == "[content_types].xml" and b"macroEnabled" in content:
        raise _Refused("quarantined", "macros", "the document is macro-enabled")
    if not name.endswith(".rels"):
        return
    try:
        root = ElementTree.fromstring(content)  # noqa: S314 - DOCTYPE is refused above
    except ElementTree.ParseError as error:
        raise _Refused("failed", "corrupt_file", "an internal XML file is damaged") from error
    for relation in root:
        external = relation.get("TargetMode") == "External"
        if external and not relation.get("Type", "").endswith("/hyperlink"):
            raise _Refused(
                "quarantined", "external_content", "the document loads content from outside"
            )


def _check_text(data: bytes) -> None:
    if data.startswith((_PDF_MAGIC, _ZIP_MAGIC, _OLE_MAGIC)):
        raise _Refused("failed", "content_mismatch", "the content is not plain text")
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        text = data.decode(encoding)
    except UnicodeDecodeError as error:
        raise _Refused("failed", "encoding", "save the text file as UTF-8") from error
    if "\x00" in text:
        raise _Refused("failed", "content_mismatch", "the content is not plain text")
    if not text.strip():
        raise _Refused("failed", "empty_file", "the file has no text")
