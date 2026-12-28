"""نمایش درست متن فارسی که انگلیسی، فرمول یا کد دارد."""
import re
from html import escape

CODE = re.compile(r"```[A-Za-z]*\n?(.*?)```", re.S)
INLINE = re.compile(r"(`[^`\n]+`|\*\*[^\n]+?\*\*)")
# یک تکه‌ی غیرفارسی: کاراکترهای انگلیسی، عدد و نمادهای ریاضی پشت سر هم
_CHAR = r"[!-~→←↔⇒≤≥≠×÷±√∑∞²³π]"
RUN = re.compile(rf"({_CHAR}+(?:[ \t]+{_CHAR}+)*)")
NEEDS_LTR = re.compile(r"[A-Za-z=+*/<>^→←↔⇒≤≥≠×÷√∑]")
MARKER = re.compile(r"^\s*([0-9۰-۹]+[.)\-]|[-*•])\s+")
PERSIAN = re.compile(r"[\u0600-\u06FF]")


def _isolate(run: str) -> str:
    """علامت‌هایی که مال جمله‌ی فارسی‌اند بیرون می‌مانند، بقیه جدا (LTR) می‌شوند."""
    if not NEEDS_LTR.search(run):
        return escape(run)
    head, tail = "", ""
    while run:
        if run[-1] in ".,:!?" or (run[-1] == ")" and run.count(")") > run.count("(")):
            run, tail = run[:-1].rstrip(), run[-1] + tail
        elif run[0] in ".,:;!?" or (run[0] == "(" and run.count("(") > run.count(")")):
            head, run = head + run[0], run[1:].lstrip()
        else:
            break
    return f"{escape(head)}<bdi dir='ltr'>{escape(run)}</bdi>{escape(tail)}"


def _inline(text: str) -> str:
    html = []
    for part in INLINE.split(text):
        if part.startswith("`") and part.endswith("`") and len(part) > 2:
            html.append(f"<code dir='ltr'>{escape(part[1:-1])}</code>")
        elif part.startswith("**") and part.endswith("**") and len(part) > 4:
            html.append(f"<b>{_inline(part[2:-2])}</b>")
        else:
            html += [_isolate(p) if i % 2 else escape(p) for i, p in enumerate(RUN.split(part))]
    return "".join(html)


def _line(line: str) -> str:
    line = line.strip().lstrip("#").replace("$", "").strip()
    if not line:
        return ""
    marker = ""
    if found := MARKER.match(line):  # شماره‌ی گام جدا می‌شود تا جابه‌جا نشود
        marker, line = found.group(1), line[found.end():]
        marker = f"<b class='marker'>{'•' if marker in '-*' else escape(marker)}</b>"
    if not PERSIAN.search(line) and re.search("[A-Za-z]", line):  # خط کاملاً انگلیسی
        return f"<div class='line' dir='ltr'>{marker}<span>{escape(line)}</span></div>"
    return f"<div class='line' dir='rtl'>{marker}<span>{_inline(line)}</span></div>"


def rich(text: str) -> str:
    html = []
    for index, piece in enumerate(CODE.split(text)):
        if index % 2:
            html.append(f"<pre dir='ltr'><code>{escape(piece.strip())}</code></pre>")
        else:
            html += [_line(line) for line in piece.splitlines()]
    return "".join(html)
