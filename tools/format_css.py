"""Lays a style sheet out: one declaration to a line, two spaces deeper inside each block, a blank line between rules. Changes spaces and
line breaks only: what stands in a selector or a value is left as it is.   python3 tools/format_css.py file.css [...]   (writes the file)"""

import re, sys

WIDE = 120


def pieces(s):
    """The sheet cut at its braces and semicolons: ("text" | "{" | "}" | ";" | "/*", text). Quotes, comments and brackets are read over, so
    a semicolon inside url(...) or a brace inside a string cuts nothing."""
    out, text, i, round_ = [], [], 0, 0

    def flush():
        t = "".join(text).strip()
        text.clear()
        if t:
            out.append(("text", t))

    while i < len(s):
        c = s[i]
        if s.startswith("/*", i):
            j = s.find("*/", i) + 2
            if "".join(text).strip():  # a comment inside a selector or a value stays where it is
                text.append(s[i:j])
            else:
                flush()
                out.append(("/*", s[i:j]))
            i = j
        elif c in "'\"":
            j = i + 1
            while s[j] != c:
                j += 2 if s[j] == "\\" else 1
            text.append(s[i : j + 1])
            i = j + 1
        elif c in "{};" and not round_:
            flush()
            out.append((c, c))
            i += 1
        else:
            round_ += (c == "(") - (c == ")")
            text.append(c)
            i += 1
    flush()
    return out


def head(t, pad):
    """A selector or an @-rule in front of a block. A long list of selectors goes one to a line, cut at the commas outside brackets."""
    t = " ".join(t.split())
    if len(pad + t) + 2 <= WIDE or t.startswith("@"):
        return pad + t
    parts, depth, start = [], 0, 0
    for i, c in enumerate(t):
        depth += (c in "([") - (c in ")]")
        if c == "," and not depth:
            parts.append(t[start : i + 1].strip())
            start = i + 1
    return f"\n{pad}".join([pad + parts[0], *parts[1:], t[start:].strip()]) if parts else pad + t


def layout(s):
    P, out, depth = pieces(s), [], 0
    for n, (kind, t) in enumerate(P):
        pad = "  " * depth
        after = P[n + 1][0] if n + 1 < len(P) else None
        if kind == "/*":
            out.append(pad + t)
        elif kind == "text" and after == "{":
            out.append(head(t, pad) + " {")
        elif (
            kind == "text"
        ):  # a declaration, or a statement like @import: the space after a property's colon means nothing
            out.append(pad + (t if t.startswith("@") else re.sub(r"^([-\w]+)\s*:\s*", r"\1: ", t)) + ";")
        elif kind == "{":
            depth += 1
        elif kind == "}":
            depth -= 1
            out.append("  " * depth + "}")
            if after not in ("}", None):
                out.append("")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    for f in sys.argv[1:]:
        s = open(f, encoding="utf-8").read()
        open(f, "w", encoding="utf-8").write(layout(s))
