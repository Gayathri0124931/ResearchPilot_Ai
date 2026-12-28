"""Reads the text of an uploaded PDF, Word, Markdown or text file."""

import io
import zipfile
from pathlib import Path

import docx
import pypdf
from docx.opc.exceptions import PackageNotFoundError

MAX_BYTES = 10 * 1024 * 1024
MAX_UNPACKED_BYTES = 100 * 1024 * 1024
MAX_PAGES = 300


class DocumentError(Exception):
    """The file cannot be used. The message is written for the person who uploaded it."""


def read_document(filename: str, data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise DocumentError("The file is larger than 10 MB")
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        text = _read_pdf(data)
    elif suffix == ".docx":
        text = _read_docx(data)
    elif suffix in (".txt", ".md"):
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise DocumentError("The text file is not saved as UTF-8") from None
    else:
        raise DocumentError("Only PDF, DOCX, TXT and MD files can be used")
    text = text.replace("\x00", "").strip()
    if len(text) < 20:
        raise DocumentError("No text was found. A scanned PDF needs text recognition first")
    return text


def _read_pdf(data: bytes) -> str:
    try:
        reader = pypdf.PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise DocumentError("The PDF is protected with a password")
        if len(reader.pages) > MAX_PAGES:
            raise DocumentError(f"The PDF has more than {MAX_PAGES} pages")
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)
    except DocumentError:
        raise
    except Exception as error:  # pypdf raises many different types for broken files
        raise DocumentError("The PDF could not be read") from error


def _read_docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(item.file_size for item in archive.infolist()) > MAX_UNPACKED_BYTES:
                raise DocumentError("The Word file is too large when unpacked")
        document = docx.Document(io.BytesIO(data))
    except (zipfile.BadZipFile, PackageNotFoundError, KeyError, ValueError) as error:
        raise DocumentError("The Word file could not be read") from error
    parts = [p.text for p in document.paragraphs]
    parts += [" | ".join(cell.text for cell in row.cells) for t in document.tables for row in t.rows]
    return "\n".join(parts)
