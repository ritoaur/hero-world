"""Lays a page's HTML out: one element to a line where a browser does not draw the line break, two spaces deeper for each level. That
is next to an element that stands on lines of its own (a <div>, a <p>, and what the page's sheet always shows as a block), and between
the children of what the sheet always lays out as flex or grid. What stands in one line of text (words, <b>, <span>, an <input> next
to a <button>) stays together as it was, and an empty element stays empty. The layout leans on the sheet: after changing `display` in a
sheet, lay the pages out again. tools/same_code.py says whether a layout is still the same page.

    python3 tools/format_html.py static/index.html      (tools/format.sh does it for all pages)
"""

import os
import re
import sys
from html.parser import HTMLParser

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tools.same_code import AS_IS, BLOCK, VOID, sheet_of, shown

WIDTH = 120


class Tree(HTMLParser):
    """The page as nested lists: an element is [tag, its start tag as written, children, whether it was closed, its classes];
    anything else is the text as written."""

    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.top = ["", "", [], False, ()]
        self.open = [self.top]
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        e = [tag, self.get_starttag_text(), [], False, tuple((dict(attrs).get("class") or "").split())]
        self.open[-1][2].append(e)
        if tag not in VOID:
            self.open.append(e)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        assert self.open[-1][0] == tag, f"</{tag}> closes <{self.open[-1][0]}>"
        self.open.pop()[3] = True

    def handle_data(self, data):
        self.open[-1][2].append(data)

    def handle_entityref(self, name):
        self.open[-1][2].append(f"&{name};")

    def handle_charref(self, name):
        self.open[-1][2].append(f"&#{name};")

    def handle_comment(self, data):
        self.open[-1][2].append(f"<!--{data}-->")

    def handle_decl(self, decl):
        self.open[-1][2].append(f"<!{decl}>")


def written(node, inside=False):
    """A node as one line: the text as it was, with every run of spaces and line breaks as one space (not inside AS_IS)."""
    if isinstance(node, str):
        return node if inside else re.sub(r"\s+", " ", node)
    tag, start, kids, closed, _ = node
    return start + "".join(written(k, inside or tag in AS_IS) for k in kids) + (f"</{tag}>" if closed else "")


def pieces(node, inside=False):
    """A node as the pieces of one line. Between two pieces a line may be broken: that is at a space in the words, never in a tag."""
    if isinstance(node, str):
        return [node] if inside else re.findall(r"\S+|\s+", re.sub(r"\s+", " ", node))
    tag, start, kids, closed, _ = node
    return [start, *(x for k in kids for x in pieces(k, inside or tag in AS_IS)), *([f"</{tag}>"] if closed else [])]


def wrapped(pad, parts):
    """The pieces as lines no wider than WIDTH where a space allows it; the space itself becomes the line break."""
    out, line = [], ""
    while parts and parts[0] == " ":
        parts = parts[1:]
    while parts and parts[-1] == " ":
        parts = parts[:-1]
    words, word = [], ""  # what cannot be broken: everything between two spaces
    for x in parts:
        if x == " ":
            words.append(word)
            word = ""
        else:
            word += x
    for w in [*words, word] if parts else []:
        if line and len(pad) + (2 if out else 0) + len(line) + 1 + len(w) > WIDTH:
            out.append(pad + ("  " if out else "") + line)
            line = w
        else:
            line = f"{line} {w}" if line else w
    if line:
        out.append(pad + ("  " if out else "") + line)
    return out


def layout(text, sheet=""):
    tags, boxes, lined = shown(sheet)
    element = lambda n: not isinstance(n, str)
    names = lambda n: {n[0], *("." + c for c in n[4])}
    block = lambda n: element(n) and n[0] in (BLOCK | tags) - lined and not names(n) & lined
    box = lambda n: (
        bool(names(n) & boxes)
        and any(element(k) for k in n[2])
        and not any(
            isinstance(k, str) and k.strip() for k in n[2]
        )  # words of its own would be a child too: left as it is
    )

    def lines(node, depth):
        pad = "  " * depth
        tag, start, kids, closed, _ = node
        apart = element if box(node) else block  # which children stand on lines of their own
        if tag in AS_IS or not any(apart(k) for k in kids):
            return wrapped(pad, pieces(node))
        out, run = [pad + start], []

        def flush():
            out.extend(wrapped(pad + "  ", [x for k in run for x in pieces(k)]))
            run.clear()

        for k in kids:
            if apart(k):
                flush()
                out.extend(lines(k, depth if tag == "html" else depth + 1))
            else:
                run.append(k)
        flush()
        if closed:
            out.append(pad + f"</{tag}>")
        return out

    out = []
    for k in Tree(text).top[2]:
        if block(k):
            out.extend(lines(k, 0))
        elif written(k).strip():
            out.append(written(k).strip())
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    for name in sys.argv[1:]:
        with open(name, encoding="utf-8") as f:
            old = f.read()
        new = layout(old, sheet_of(name))
        if new != old:
            with open(name, "w", encoding="utf-8") as f:
                f.write(new)
