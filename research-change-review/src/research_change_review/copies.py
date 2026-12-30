"""Copies of a page in plain text and in PDF, for whoever does not read Markdown. Only the standard library is used.

The page in Markdown is still the one that counts. The same page always gives the same copies, byte for byte: that is why a
copy that was altered can be noticed. Nothing here reads HTML, opens a link or uses the network.
"""
from __future__ import annotations

import os
import re

NOTE = {"en": "Reading copy of %s, which is the one that counts.", "es": "Copia de lectura de %s, que es la que vale."}
KINDS = (".txt", ".pdf")

# Widths of the letters of Helvetica, normal and bold, from the space to the last of Windows-1252, in thousandths of the size.
_NORMAL = [int(x) for x in (
    "278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 278 278 584 584 584 556 1015 667 667 "
    "722 722 667 611 778 722 278 500 667 556 833 722 778 667 778 722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 556 556 500 556 556 "
    "278 556 556 222 222 500 222 833 556 556 556 556 333 500 278 556 500 722 500 500 500 334 260 334 584 350 556 350 222 556 333 1000 556 556 333 "
    "1000 667 333 1000 350 611 350 350 222 222 333 333 350 556 1000 333 1000 500 333 944 350 500 667 278 333 556 556 556 556 260 556 333 737 370 "
    "556 584 333 737 333 400 584 333 333 333 556 537 278 333 333 365 556 834 834 834 611 667 667 667 667 667 667 1000 722 667 667 667 667 278 278 "
    "278 278 722 722 778 778 778 778 778 584 778 722 722 722 722 667 667 611 556 556 556 556 556 556 889 500 556 556 556 556 278 278 278 278 556 "
    "556 556 556 556 556 556 584 611 556 556 556 556 500 556 500 "
).split()]
_BOLD = [int(x) for x in (
    "278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 333 333 584 584 584 611 975 722 722 "
    "722 722 667 611 778 722 278 556 722 611 833 722 778 667 778 722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 556 611 556 611 556 "
    "333 611 611 278 278 556 278 889 611 611 611 611 389 556 333 611 556 778 556 556 500 389 280 389 584 350 556 350 278 556 500 1000 556 556 333 "
    "1000 667 333 1000 350 611 350 350 278 278 500 500 350 556 1000 333 1000 556 333 944 350 500 667 278 333 556 556 556 556 280 556 333 737 370 "
    "556 584 333 737 333 400 584 333 333 333 611 556 278 333 333 365 556 834 834 834 611 722 722 722 722 722 722 1000 722 667 667 667 667 278 278 "
    "278 278 722 722 778 778 778 778 778 584 778 722 722 722 722 667 667 611 556 556 556 556 556 556 889 556 556 556 556 556 278 278 278 278 611 "
    "611 611 611 611 611 611 584 611 611 611 611 611 556 611 556 "
).split()]
_WIDE, _HIGH, _SIDE, _TOP, _FOOT = 595, 842, 56, 60, 62        # A4, in points


def _runs(text: str) -> list[tuple[str, str]]:
    """[(piece, style)], with style "", "b" (bold), "i" (italic) or "c" (code). What the page escaped is shown as it is."""
    out, style = [], ""
    for m in re.finditer(r"\\(.)|(\*\*)|(\*)|`([^`]*)`|([^\\*`]+|.)", text, re.S):
        if m.group(2):
            style = "" if style == "b" else "b"
        elif m.group(3):
            style = "" if style == "i" else "i"
        elif m.group(4) is not None:
            out.append((m.group(4), "c"))
        else:
            out.append((m.group(1) or m.group(5), style))
    return out


def _cells(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def _blocks(page: str) -> list[tuple[str, object]]:
    """The page, in pieces: ("h1" | "h2" | "li" | "p", runs) or ("table", rows of runs)."""
    out: list[tuple[str, object]] = []
    for line in page.split("\n"):
        s = line.strip()
        if s.startswith("|"):
            cells = _cells(s)
            if all(re.fullmatch(r":?-+:?", c) for c in cells):
                if out and out[-1][0] == "table" and len(out[-1][1]) == 1:                     # what is above the line is the heading
                    out[-1][1][0] = [[(t, "b") for t, _ in c] for c in out[-1][1][0]]          # type: ignore[index]
                continue
            if not any(cells):
                continue
            if not out or out[-1][0] != "table":
                out.append(("table", []))
            out[-1][1].append([_runs(c) for c in cells])       # type: ignore[attr-defined]
        elif not s:
            out.append(("gap", None))
        else:
            kind, body = next(((k, s[len(p):]) for p, k in (("## ", "h2"), ("# ", "h1"), ("- ", "li")) if s.startswith(p)), ("p", s))
            out.append((kind, _runs(body)))
    return [b for b in out if b[0] != "gap"]


def _wrap(runs, width: float, measure) -> list[list[tuple[str, str]]]:
    """Lines no wider than `width`. A word that does not fit on a line of its own is cut."""
    lines, line, used = [], [], 0.0
    for text, style in runs:
        for word in re.findall(r"\s+|\S+", text):
            size = measure(word, style)
            if used + size > width and not word.isspace() and line:
                lines.append(line)
                line, used = [], 0.0
            while size > width and len(word) > 1:
                n = next((i for i in range(1, len(word)) if measure(word[:i + 1], style) > width), len(word))
                if n == len(word):
                    break
                lines.append([(word[:n], style)])
                word = word[n:]
                size = measure(word, style)
            if word.isspace() and not line:
                continue
            line.append((word, style))
            used += size
    return [*lines, line] if line or not lines else lines


def _columns(rows, width: float, measure) -> list[float]:
    """Each column takes what it needs; if they do not fit, the widest ones give way."""
    n = max(map(len, rows))
    need = [max((sum(measure(t, s) for t, s in r[i]) for r in rows if i < len(r)), default=0.0) + measure("  ", "b") for i in range(n)]
    left, open_, out = width, list(range(n)), [0.0] * n
    while open_:
        share = left / len(open_)
        small = [i for i in open_ if need[i] <= share]
        for i in small or open_:
            out[i] = need[i] if small else share
        left -= sum(out[i] for i in small)
        open_ = [i for i in open_ if i not in small] if small else []
    return out


def to_text(page: str, note: str = "") -> str:
    def measure(t, _s):
        return float(len(t))

    def plain(line):
        return "".join(t for t, _ in line).rstrip()

    out: list[str] = []
    for kind, body in _blocks(page):
        if kind == "table":
            cols = _columns(body, 100.0, measure)
            out.append("")
            for r in body:
                cells = [[plain(x) for x in _wrap(c, max(1.0, cols[i] - 2), measure)] for i, c in enumerate(r)]
                for k in range(max(map(len, cells))):
                    out.append("".join((c[k] if k < len(c) else "").ljust(int(cols[i])) for i, c in enumerate(cells)).rstrip())
            out.append("")
        elif kind == "li":
            lines = [plain(x) for x in _wrap(body, 98.0, measure)]
            out += ["- " + lines[0], *["  " + x for x in lines[1:]]]
        else:
            lines = [plain(x) for x in _wrap(body, 100.0, measure)]
            under = {"h1": "=", "h2": "-"}.get(kind)
            out += ["", *lines, *([under * max(map(len, lines))] if under else []), ""]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join([*out, "", note])).strip()
    return text + "\n"


def _latin(text: str) -> str:
    """The letters that these fonts have. Any other is written with its number, never dropped in silence."""
    out = []
    for c in text:
        try:
            b = c.encode("cp1252")
            out.append(c if b[0] >= 32 else " ")
        except UnicodeEncodeError:
            out.append("[U+%04X]" % ord(c))
    return "".join(out)


def _measure(size: float):
    def m(text, style):
        if style == "c":
            return len(_latin(text)) * 0.6 * size
        table = _BOLD if style == "b" else _NORMAL
        return sum(table[b - 32] for b in _latin(text).encode("cp1252")) * size / 1000
    return m


def to_pdf(page: str, note: str = "", language: str = "en") -> bytes:
    pages: list[list[str]] = [[]]
    y = float(_HIGH - _TOP)

    def put(x, at, line, size):
        m = _measure(size)
        for text, style in line:
            font = {"b": "F2", "i": "F3", "c": "F4"}.get(style, "F1")
            pages[-1].append("BT /%s %g Tf %.2f %.2f Td <%s> Tj ET" % (font, size, x, at, _latin(text).encode("cp1252").hex()))
            x += m(text, style)

    def room(h):
        nonlocal y
        if y - h < _FOOT:
            pages.append([])
            y = float(_HIGH - _TOP)

    full = float(_WIDE - 2 * _SIDE)
    for kind, body in _blocks(page):
        if kind == "table":
            size, step, m = 9.5, 13.0, _measure(9.5)
            cols = _columns(body, full, m)
            y -= 2
            for r in body:
                cells = [_wrap(c, cols[i] - m("  ", "b"), m) for i, c in enumerate(r)]
                tall = max(map(len, cells))
                room(min(tall, 40) * step + 6)
                for k in range(tall):
                    room(step)
                    y -= step
                    for i, c in enumerate(cells):
                        if k < len(c):
                            put(_SIDE + sum(cols[:i]), y, c[k], size)
                y -= 5
                pages[-1].append("0.75 G 0.5 w %d %.2f m %d %.2f l S" % (_SIDE, y, _WIDE - _SIDE, y))
            y -= 10
            continue
        size = {"h1": 16.0, "h2": 12.5}.get(kind, 10.5)
        step, move = size * 1.32, 14.0 if kind == "li" else 0.0
        if kind in ("h1", "h2"):
            body = [(t, "b") for t, _ in body]
            y -= 8 if y < _HIGH - _TOP else 0
            room(step + 30)                                     # a title does not stay alone at the foot of a page
        for k, line in enumerate(_wrap(body, full - move, _measure(size))):
            room(step)
            y -= step
            if kind == "li" and k == 0:
                put(_SIDE + 3, y, [("\u2022", "")], size)
            put(_SIDE + move, y, line, size)
        y -= {"li": 2.5, "h1": 6, "h2": 3}.get(kind, 6)

    small = _measure(8)
    for k, p in enumerate(pages):
        pages.append(p)
        put(_SIDE, 36, [(note, "")], 8)
        n = "%d / %d" % (k + 1, len(pages) - 1)
        put(_WIDE - _SIDE - small(n, ""), 36, [(n, "")], 8)
        pages.pop()

    title = next((("".join(t for t, _ in b)) for k, b in _blocks(page) if k == "h1"), "")
    objects = ["<< /Type /Catalog /Pages 2 0 R /Lang (%s) >>" % ("es" if language == "es" else "en"),
               "<< /Type /Pages /Count %d /Kids [%s] >>" % (len(pages), " ".join("%d 0 R" % (8 + 2 * i) for i in range(len(pages)))),
               *["<< /Type /Font /Subtype /Type1 /BaseFont /%s /Encoding /WinAnsiEncoding >>" % f for f in ("Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Courier")],
               "<< /Title <%s> >>" % ("\ufeff" + title).encode("utf-16-be").hex()]
    for i, p in enumerate(pages):
        content = "\n".join(p)
        objects.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Contents %d 0 R /Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R /F4 6 0 R >> >> >>"
                       % (_WIDE, _HIGH, 9 + 2 * i))
        objects.append("<< /Length %d >>\nstream\n%s\nendstream" % (len(content), content))
    data, places = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n", []
    for i, o in enumerate(objects):
        places.append(len(data))
        data += ("%d 0 obj\n%s\nendobj\n" % (i + 1, o)).encode("ascii")
    table = "".join("%010d 00000 n \n" % x for x in places)
    return data + ("xref\n0 %d\n0000000000 65535 f \n%strailer\n<< /Size %d /Root 1 0 R /Info 7 0 R >>\nstartxref\n%d\n%%%%EOF\n"
                   % (len(objects) + 1, table, len(objects) + 1, len(data))).encode("ascii")


def copies(page: str, name: str, language: str = "en") -> dict[str, bytes]:
    """{".txt": ..., ".pdf": ...} of a page. `name` is the file that counts, for the note at the foot."""
    note = NOTE["es" if language == "es" else "en"] % name
    return {".txt": to_text(page, note).encode("utf-8"), ".pdf": to_pdf(page, note, language)}


def write_copies(path: str, language: str = "en") -> list[str]:
    """Writes the two copies next to a page in Markdown, in place of the ones that were there. Returns their paths."""
    with open(path, encoding="utf-8") as f:
        page = f.read()
    out = []
    for end, data in copies(page, os.path.basename(path), language).items():
        out.append(os.path.splitext(path)[0] + end)
        with open(out[-1], "wb") as g:
            g.write(data)
    return out
