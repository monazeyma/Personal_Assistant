"""متن فایل را به صورت لیستی از (شماره‌ی صفحه، متن) برمی‌گرداند."""
from io import BytesIO

MAX_CHARS = 20000


def read_file(name: str, data: bytes) -> list:
    name = name.lower()
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        pages = [(n, p.extract_text() or "")
                 for n, p in enumerate(PdfReader(BytesIO(data)).pages, 1)]
    elif name.endswith(".docx"):
        from docx import Document
        doc = Document(BytesIO(data))
        lines = [p.text for p in doc.paragraphs]
        lines += [c.text for t in doc.tables for r in t.rows for c in r.cells]
        pages = [(1, "\n".join(lines))]
    else:
        pages = [(1, data.decode("utf-8-sig", errors="replace"))]

    pages = [(n, text.strip()) for n, text in pages if text.strip()]
    if not pages:
        raise ValueError("متنی در فایل پیدا نشد. PDF اسکن‌شده پشتیبانی نمی‌شود.")
    return pages


def shorten(pages: list) -> tuple[list, bool]:
    """اگر متن طولانی است، از بخش‌های مختلف فایل برمی‌دارد."""
    if sum(len(text) for _, text in pages) <= MAX_CHARS:
        return pages, False
    step = max(1, len(pages) // 20)
    chosen = pages[::step][:20]
    share = MAX_CHARS // len(chosen)
    return [(n, text[:share]) for n, text in chosen], True