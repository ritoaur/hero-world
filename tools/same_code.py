"""Says whether two versions of a page script or style sheet are the same code: only spaces and line breaks may differ, and no line break may
have moved to a place where JavaScript reads it as the end of a statement. For two versions of a page it says whether a browser draws
them the same: only spaces it does not draw may differ.   python3 tools/same_code.py old.js new.js   (or two .css or .html files)"""

import os, re, sys
from html.parser import HTMLParser

PUNCT = sorted(
    ">>>= ... === !== **= <<= >>= >>> &&= ||= ??= => == != <= >= && || ?? ?. ++ -- += -= *= /= %= &= |= ^= << >> ** "
    "{ } ( ) [ ] ; , < > + - * / % & | ^ ! ~ ? : = . @ #".split(),
    key=len,
    reverse=True,
)
WORD = re.compile(r"[A-Za-z_$\u0080-\uffff][\w$\u0080-\uffff]*")
NUMBER = re.compile(r"0[xXbBoO][\da-fA-F_]+n?|(?:\d[\d_]*\.?[\d_]*|\.\d[\d_]*)(?:[eE][+-]?\d+)?n?")
BEFORE_REGEX = set("return typeof instanceof in of new delete void throw case do else yield await".split())
NO_BREAK_AFTER = {
    "return",
    "break",
    "continue",
    "throw",
    "yield",
    "async",
}  # a line break after these ends the statement
NO_BREAK_BEFORE = {"++", "--", "=>"}


def quoted(s, i):
    q, i = s[i], i + 1
    while s[i] != q:
        i += 2 if s[i] == "\\" else 1
    return i + 1


def regex(s, i):
    i, inside = i + 1, False
    while s[i] != "/" or inside:
        if s[i] == "\n":
            raise ValueError("a line break inside what was read as a regular expression")
        inside = s[i] == "[" or inside and s[i] != "]"
        i += 2 if s[i] == "\\" else 1
    return WORD.match(s, i + 1).end() if WORD.match(s, i + 1) else i + 1


def script(s):
    """[(token, a line break stood before it)]. Comments are tokens too, with their spaces squeezed: a formatter may indent them. The text
    of a template literal is kept letter for letter; the code inside its ${...} is read as code."""
    out, broke, last = [], False, None

    def put(text, i):
        nonlocal broke, last
        out.append((text, broke))
        broke, last = False, text
        return i

    def literal(i):
        """From behind a ` or behind the } that ends a ${...}: the text up to the next ${ or the closing `."""
        j = i
        while s[j] != "`" and not s.startswith("${", j):
            j += 2 if s[j] == "\\" else 1
        if s[j] == "`":
            return put("text:" + s[i:j] + "`", j + 1)
        return literal(code(put("text:" + s[i:j] + "${", j + 2), True))

    def code(i, inside=False):
        nonlocal broke, last
        depth = 0
        while i < len(s):
            c = s[i]
            if c in " \t\r\n\f\v\u00a0\ufeff\u2028\u2029":
                broke |= c in "\n\r\u2028\u2029"
                i += 1
            elif s.startswith("//", i) or s.startswith("/*", i):
                j = s.find("\n", i) if s[i + 1] == "/" else s.find("*/", i) + 2
                j = len(s) if j < i else j
                out.append((" ".join(s[i:j].split()), broke))
                broke = "\n" in s[i:j] or s[i + 1] == "/"
                i = j
            elif c == "`":
                i = literal(put("`", i + 1))
            elif c in "'\"":
                i = put(s[i : quoted(s, i)], quoted(s, i))
            elif c == "/" and (
                last is None
                or last in BEFORE_REGEX
                or not (WORD.fullmatch(last) or last[0].isdigit() or last[-1] in ")]}'\"`")
            ):
                i = put(s[i : regex(s, i)], regex(s, i))
            elif m := NUMBER.match(s, i) if c.isdigit() or c == "." and s[i + 1 : i + 2].isdigit() else None:
                i = put(m.group(), m.end())
            elif m := WORD.match(s, i):
                i = put(m.group(), m.end())
            else:
                p = next((p for p in PUNCT if s.startswith(p, i)), None)
                if p == "?." and s[i + 2 : i + 3].isdigit():
                    p = "?"  # a ? b : c with a number like .5, not the ?. of a?.b
                if p is None:
                    raise ValueError(f"a character this does not know at {i}: {s[i : i + 20]!r}")
                depth += (p == "{") - (p == "}")
                if inside and depth < 0:
                    return put("}", i + 1)
                i = put(p, i + len(p))
        if inside:
            raise ValueError("a template literal that does not end")
        return i

    code(0)
    return out


def dense(s):
    """A script without its layout: no comments, no spaces but those that keep two words apart, and one line for each statement at the
    top. The tests that look for a piece of the page's code read this, so that they do not depend on how the code is laid out."""
    out, depth, last = [], 0, ""
    for t, _ in script(s):
        if t.startswith(("//", "/*")):
            continue
        text = t.startswith("text:")
        t = t[5:] if text else t
        if not text and last and last != "`":
            glued = (last[-1].isalnum() or last[-1] in "_$") and (t[0].isalnum() or t[0] in "_$")
            if depth == 0 and (
                out[-1] == ";" or out[-1] == "}" and WORD.match(t) and t not in ("else", "catch", "finally", "while")
            ):
                out.append("\n")
            elif glued or last[-1] in "+-" and t[0] == last[-1] or last[-1] == "/" and t[0] in "/*":
                out.append(" ")
        depth += (t in ("(", "[", "{") or text and t.endswith("${")) - (t in (")", "]", "}"))
        out.append(t)
        last = "" if text and t.endswith("`") else t
    return "".join(out) + "\n"


def page(name):
    """One of the page's scripts, dense: for the tests."""
    from pathlib import Path

    return dense((Path(__file__).parent.parent / "static" / name).read_text(encoding="utf-8"))


def scripts(a, b):
    A, B = script(a), script(b)
    for n, (x, y) in enumerate(zip(A, B)):
        if x[0] != y[0]:
            return f"token {n} differs: {x[0][:60]!r} became {y[0][:60]!r} (after {' '.join(t for t, _ in A[max(0, n - 6) : n])!r})"
    if len(A) != len(B):
        return f"{len(A)} tokens became {len(B)}"
    for n in range(1, len(A)):
        if A[n][1] != B[n][1] and (A[n - 1][0] in NO_BREAK_AFTER and A[n][0] not in "};" or A[n][0] in NO_BREAK_BEFORE):
            return f"a line break {'came' if B[n][1] else 'went'} between {A[n - 1][0]!r} and {A[n][0][:40]!r}: that changes what the code does"
    return None


def style(s):
    """A style sheet with every space that means nothing taken out: next to a brace, a semicolon or a comma, and after a property's colon. What
    stands in quotes is kept letter for letter. What is left differs only if the sheets differ."""
    kept = []

    def keep(m):
        kept.append(m.group() if m.group()[0] != "/" else " ".join(m.group().split()))
        return f"\x00{len(kept) - 1}\x00"

    t = re.sub(r"/\*.*?\*/|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'", keep, s, flags=re.S)
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r" ?([{};,]) ?", r"\1", t)  # spaces next to a brace or a semicolon mean nothing
    t = re.sub(
        r" ?(\x00\d+\x00) ?(?=[{}]|\x00|$)|(?:(?<=[{};])|^)(\x00\d+\x00) ?", lambda m: m.group(1) or m.group(2), t
    )  # nor around a comment between rules
    t = re.sub(r"([{;])([-\w]+) ?: ?", r"\1\2:", t)  # nor after a property's name and its colon
    t = re.sub(r";}", "}", t)  # nor does the last semicolon of a block
    return re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m.group(1))], t).strip()


def styles(a, b):
    A, B = style(a), style(b)
    if A == B:
        return None
    n = next((i for i, (x, y) in enumerate(zip(A, B)) if x != y), min(len(A), len(B)))
    return f"differs at {n}: {A[max(0, n - 30) : n + 30]!r} became {B[max(0, n - 30) : n + 30]!r}"


# --- pages -----------------------------------------------------------------------------------
BLOCK = set(
    "html head body main section article aside header footer nav div p h1 h2 h3 h4 h5 h6 ul ol li table thead tbody tr td th form "
    "fieldset legend details summary title meta link script style".split()
)  # what a browser sets on lines of its own, whatever the sheet says about the rest
VOID = set("meta link input br hr img source col area base embed track wbr".split())
AS_IS = {"script", "style", "textarea", "pre"}  # what is inside these is not the page's to lay out
SOLID, FLEX = {"block", "flex", "grid", "list-item", "table"}, {"flex", "grid", "inline-flex", "inline-grid"}


def shown(sheet):
    """What a sheet says about display, as far as a layout may lean on it: the tags it always sets on lines of their own; the names
    (tags, and classes written with their dot) it always lays out as flex or grid, where spaces between the children are not drawn;
    and the names it shows within a line of text anywhere. For the first two a name counts only if a rule for it alone says so and no
    other rule about it says anything else."""
    said, alone = {}, {}
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", sheet, flags=re.S)):
        for d in re.findall(r"(?:^|;)\s*display\s*:\s*([a-z-]+)", body):
            for s in sel.split(","):
                subject = re.split(r"[\s>+~]+", s.strip())[-1]
                for name in re.findall(r"\.[\w-]+|^[a-z][a-z0-9]*", subject):
                    said.setdefault(name, set()).add(d)
                    if name == s.strip():
                        alone.setdefault(name, set()).add(d)
    sure = lambda name, kinds: bool(alone.get(name, set()) & kinds) and said[name] <= kinds | {"none"}
    return (
        {n for n in said if n[0] != "." and sure(n, SOLID)},
        {n for n in said if sure(n, FLEX)},
        {
            n for n in said if not said[n] <= SOLID | {"none"}
        },  # shown within a line of text somewhere: never taken for a block
    )


def sheet_of(page_file):
    """The text of the sheets a page names, read from beside it."""
    with open(page_file, encoding="utf-8") as f:
        names = re.findall(r"<link[^>]*rel=\"stylesheet\"[^>]*href=\"/?([^\"]+)\"", f.read())
    out = ""
    for n in names:
        with open(os.path.join(os.path.dirname(page_file), n), encoding="utf-8") as f:
            out += f.read() + "\n"
    return out


class Seen(HTMLParser):
    """A page as a flat list of what was written: ("<", tag, the tag as written, its classes), (">", tag), ("text", the text, whether
    it stands as it is)."""

    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.all, self.open = [], []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.all.append(("<", tag, self.get_starttag_text(), tuple((dict(attrs).get("class") or "").split())))
        if tag not in VOID:
            self.open.append(tag)

    def handle_endtag(self, tag):
        if tag not in VOID:
            assert self.open and self.open.pop() == tag, f"</{tag}> closes another element"
            self.all.append((">", tag))

    def text(self, s):
        as_is = bool(set(self.open) & AS_IS)
        if self.all and self.all[-1][0] == "text" and self.all[-1][2] == as_is:
            s = self.all.pop()[1] + s
        self.all.append(("text", s, as_is))

    handle_data = text
    handle_entityref = lambda self, name: self.text(f"&{name};")
    handle_charref = lambda self, name: self.text(f"&#{name};")
    handle_comment = lambda self, data: self.text(f"<!--{data}-->")
    handle_decl = lambda self, decl: self.text(f"<!{decl}>")


def drawn(text, sheet=""):
    """A page without the spaces and line breaks a browser does not draw: those next to the tag of an element that stands on lines of
    its own, and those between the children of a flex or grid box. An empty element with a space in it is not empty, and stays so."""
    tags, boxes, lined = shown(sheet)
    names = lambda e: {e[1], *("." + c for c in e[3])}
    block = lambda x: x is None or (x[0] == "<" and x[1] in (BLOCK | tags) - lined and not names(x) & lined)
    box = lambda e: bool(names(e) & boxes)
    seen, out, inside = [], [], []
    for x in Seen(text).all:  # an end tag is given what its start tag was, so both are judged alike
        if x[0] == "<" and x[1] not in VOID:
            inside.append(x)
        seen.append(("<", *inside.pop()[1:], True) if x[0] == ">" else x)
    for i, x in enumerate(seen):
        if x[0] == "<" and len(x) == 5:
            inside.pop()
            out.append(f"</{x[1]}>")
        elif x[0] == "<":
            out.append(x[2])
            if x[1] not in VOID:
                inside.append(x)
        elif x[2]:
            out.append(x[1])
        else:
            before, after = seen[i - 1] if i else None, seen[i + 1] if i + 1 < len(seen) else None
            s = re.sub(r"\s+", " ", x[1])
            if s == " ":
                empty = before and after and len(before) == 4 and len(after) == 5 and before is inside[-1]
                if not empty and (block(before) or block(after) or (inside and box(inside[-1]))):
                    continue
            else:
                s = s.lstrip() if block(before) else s
                s = s.rstrip() if block(after) else s
            out.append(s)
    return out


def pages(a, b, sheet=""):
    """Why two pages are not drawn the same, or nothing."""
    A, B = drawn(a, sheet), drawn(b, sheet)
    if A == B:
        return ""
    n = next((i for i, (x, y) in enumerate(zip(A, B)) if x != y), min(len(A), len(B)))
    return f"differs at piece {n}: {A[max(0, n - 2) : n + 2]!r} became {B[max(0, n - 2) : n + 2]!r}"


def same(old, new):
    a, b = open(old, encoding="utf-8").read(), open(new, encoding="utf-8").read()
    if old.endswith(".html"):
        return pages(a, b, sheet_of(old))
    return (styles if old.endswith(".css") else scripts)(a, b)


if __name__ == "__main__":
    why = same(sys.argv[1], sys.argv[2])
    print(f"{sys.argv[2]}: " + (why or "the same code"))
    sys.exit(bool(why))
