"""The tools that lay the page's code out, and the check that a layout changed nothing. No model.   python3 tests/test_layout.py [scripts sheets drawn pages]"""

from root import ROOT  # first: the way to the game's code
import re, shutil, subprocess, sys, tempfile
from pathlib import Path

from tools import format_css, format_html, same_code

HERE = ROOT


def scripts():
    """Two scripts are the same code when only spaces and line breaks differ, and no line break moved to where JavaScript ends a statement."""
    changed = [
        ("return a+b;", "return\na+b;"),  # returns nothing now
        ("return\n-x", "return -x"),
        ("throw e", "throw\ne"),
        ("const f = (a) => a", "const f = (a)\n=> a"),
        ("i\n++\nj", "i++\nj"),
        ("a = b + +c;", "a = b ++c;"),
        ("typeof x", "typeofx"),
        ("f(a, b)", "f(a b)"),
        ("a = b\n(c)", "a = b;\n(c)"),
        ("a?.5:b", "a?.b"),
        ("x = 'a b';", "x = 'a  b';"),  # a space inside quotes is part of the text
        ("x = `a ${b} c`", "x = `a  ${b} c`"),
        ("x = `a ${b} c`", "x = `a ${b}  c`"),
        ("x = `a ${b+ +c}`", "x = `a ${b++c}`"),
        ("x = `${`in ${a}`}`", "x = `${`in  ${a}`}`"),
        ("a = /x y/.test(s)", "a = /x  y/.test(s)"),
        ("a; // one", "a; // two"),
    ]
    same = [
        ("a=b+c;if(x){y()}", "a = b + c;\nif (x) {\n  y()\n}"),
        ("f(a,b);/* c  d */g()", "f(a, b);\n/* c d */\ng()"),
        ("x=a?b:c", "x = a ?\n  b :\n  c"),
        ("a = b / c / d", "a = b /\n c / d"),
        ("x=`a ${b+c} d ${`e${f}`}`", "x = `a ${b + c} d ${`e${ f }`}`"),
        ("x=`a{b}`;y={c:`${d}`}", "x = `a{b}`;\ny = {c: `${d}`}"),
        ("if(a){return}", "if (a) {\n  return\n}"),
        ("q=s?.5:a?.b", "q = s ? .5 : a?.b"),
    ]
    assert all(same_code.scripts(a, b) for a, b in changed), [p for p in changed if not same_code.scripts(*p)]
    assert not any(same_code.scripts(a, b) for a, b in same), [
        (p, same_code.scripts(*p)) for p in same if same_code.scripts(*p)
    ]
    d = same_code.dense(
        "const a = `x ${b + c} y`;  // note\nfunction f() { return a + +b }\nconst g = () => { i++; }; SIGN.x = 1 / 2 / 3;"
    )
    assert d == "const a=`x ${b+c} y`;\nfunction f(){return a+ +b}\nconst g=()=>{i++;};\nSIGN.x=1/2/3;\n", d
    for f in sorted((HERE / "static").glob("*.js")):  # the tests look into the page's scripts through this
        text = f.read_text()
        code = [t for t, _ in same_code.script(text) if not t.startswith(("//", "/*"))]
        assert [t for t, _ in same_code.script(same_code.dense(text))] == code, (
            f.name
        )  # nothing but the comments is gone
    print("  noticed", len(changed), "changes, passed", len(same), "layouts")


def sheets():
    """The same for style sheets, and the tool that lays them out changes nothing but the layout."""
    changed = [
        ("a b{c:d}", "a>b{c:d}"),
        ("a{margin:1px 2px}", "a{margin:1px2px}"),
        ("a:hover{c:d}", "a :hover{c:d}"),
        ("a{b:calc(1px + 2px)}", "a{b:calc(1px+2px)}"),
        ("a{b:'x y'}", "a{b:'x  y'}"),
        ("a{b:c}", "a{b:d}"),
        ("a{b:c}/* x */", "a{b:c}/* y */"),
        ("a/* x */b{c:d}", "a /* x */ b{c:d}"),
    ]
    same = [
        ("a,b{c:d;e:f}", "a,b {\n  c: d;\n  e: f;\n}\n"),
        ("@media (max-width:9px){a{b:c}}", "@media (max-width:9px) {\n  a {\n    b: c;\n  }\n}"),
        ("/* x */a{b:c}/* y */d{e:f}", "/* x */\na {\n  b: c;\n}\n\n/* y */\nd {\n  e: f;\n}\n"),
    ]
    assert all(same_code.styles(a, b) for a, b in changed), [p for p in changed if not same_code.styles(*p)]
    assert not any(same_code.styles(a, b) for a, b in same), [
        (p, same_code.styles(*p)) for p in same if same_code.styles(*p)
    ]
    tight = (
        ':root{--a:#123;--b:url("x;y{z}.png")}/* a note */a,b>c{color:red;font:1px/2 "A B",serif}'
        "@media(max-width:9px){.x{margin:0 auto}.y:hover{top:calc(1px + 2px)}}@import url(a.css);"
        + ",".join(f".selector-number-{i} > li" for i in range(9))
        + "{d:e}"
    )
    out = format_css.layout(tight)
    assert (
        not same_code.styles(tight, out) and format_css.layout(out) == out
    )  # the same sheet, and a second pass changes nothing
    assert (
        '  --b: url("x;y{z}.png");\n' in out
        and "\n/* a note */\na,b>c {\n  color: red;\n" in out
        and "\n@import url(a.css);\n" in out
    )
    assert (
        "    top: calc(1px + 2px);\n  }\n}\n" in out
        and max(map(len, out.split("\n"))) <= 120
        and ".selector-number-3 > li,\n" in out
    )
    print("  noticed", len(changed), "changes, passed", len(same), "layouts")


def pages():
    """The page's own files are in the layout: laying them out again changes nothing. (The scripts need clang-format; without it, only
    the sheets are looked at.)"""
    for f in sorted((HERE / "static").glob("*.css")):
        assert format_css.layout(f.read_text()) == f.read_text(), f"{f.name} is not laid out: run tools/format.sh"
    html = sorted((HERE / "static").glob("*.html"))
    for f in html:  # a page's layout leans on its sheet: a changed `display` there can ask for another layout
        assert format_html.layout(f.read_text(), same_code.sheet_of(str(f))) == f.read_text(), (
            f"{f.name} is not laid out: run tools/format.sh"
        )
        assert max(map(len, f.read_text().split("\n"))) <= 160, f.name
    child = [
        f"{f.name}: {w}"
        for f in (HERE / "static").glob("*.js")
        for w in ("firstChild", "lastChild", "childNodes", "nextSibling", "previousSibling")
        if re.search(rf"\b{w}\b", f.read_text())
    ]
    assert not child, child  # these count the spaces between a page's tags; firstElementChild and children do not
    cf = shutil.which("clang-format") or (
        subprocess.run(["xcrun", "--find", "clang-format"], capture_output=True, text=True).stdout.strip()
        if shutil.which("xcrun")
        else ""
    )
    js = sorted((HERE / "static").glob("*.js"))
    wide = [f"{f.name}:{n}" for f in js for n, l in enumerate(f.read_text().split("\n"), 1) if len(l) > 160]
    assert len(wide) <= 2, wide  # a long text in quotes cannot be broken; code can
    if not cf:
        print("  no clang-format here: the scripts' layout was not looked at")
        return
    with tempfile.TemporaryDirectory() as d:
        for f in js:
            new = Path(d) / f.name
            new.write_text(f.read_text())
            subprocess.run([cf, f"--style=file:{HERE / '.clang-format'}", "-i", str(new)], check=True)
            assert not same_code.scripts(f.read_text(), new.read_text()), f.name
            assert new.read_text() == f.read_text(), f"{f.name} is not laid out: run tools/format.sh"
    print("  laid out:", len(js), "scripts,", len(list((HERE / "static").glob("*.css"))), "sheets,", len(html), "pages")


def drawn():
    """Two pages are drawn the same when only spaces differ that a browser does not draw: next to an element that stands on lines of
    its own, and between the children of a flex or grid box. What the sheet says decides what those are."""
    sheet = (
        "label{display:block} .row{display:flex} .tabs{display:flex} @media(max-width:9px){.tabs{display:block}}"
        " .chip{display:inline-block} nav{display:grid} .wide nav{display:inline} span.x{display:block}"
    )
    assert same_code.shown(sheet) == ({"label"}, {"label", ".row"} - {"label"}, {".chip", "nav"})
    changed = [
        ("<p><b>a</b><i>b</i></p>", "<p><b>a</b> <i>b</i></p>"),  # a space between two words is drawn
        ("<p><b>a</b> <i>b</i></p>", "<p><b>a</b><i>b</i></p>"),
        ("<div><input><button>Go</button></div>", "<div><input>\n<button>Go</button></div>"),
        ("<ul></ul>", "<ul>\n</ul>"),  # no longer empty: a sheet's :empty and a script's firstChild see it
        ("<p>a b</p>", "<p>ab</p>"),
        ("<p>a</p>", "<p>b</p>"),
        ('<p class="a">x</p>', '<p class="b">x</p>'),
        ("<textarea>a\nb</textarea>", "<textarea>a b</textarea>"),
        (
            '<div class="tabs"><b>a</b><b>b</b></div>',
            '<div class="tabs"><b>a</b>\n<b>b</b></div>',
        ),  # a block on a small screen
        (
            '<div><div class="chip">a</div><div class="chip">b</div></div>',
            '<div><div class="chip">a</div>\n<div class="chip">b</div></div>',
        ),
        ("<p><nav>a</nav><nav>b</nav></p>", "<p><nav>a</nav>\n<nav>b</nav></p>"),  # within a line somewhere
        (
            '<div><span class="x">a</span><span class="x">b</span></div>',
            '<div><span class="x">a</span>\n<span class="x">b</span></div>',
        ),
        ('<div class="row">a<b>b</b></div>', '<div class="row">a <b>b</b></div>'),
    ]
    same = [
        ("<div><p>a</p><p>b</p></div>", "<div>\n  <p>a</p>\n  <p>b</p>\n</div>\n"),
        ("<div><b>a</b> <i>b</i><p>c</p></div>", "<div>\n  <b>a</b>\n  <i>b</i>\n  <p>c</p>\n</div>"),
        ("<p>one two three</p>", "<p>one two\n  three</p>"),
        ("<ul><li><b>a</b><i>b</i></li></ul>", "<ul>\n  <li><b>a</b><i>b</i></li>\n</ul>"),
        ("<div><label>a</label><input></div>", "<div>\n  <label>a</label>\n  <input>\n</div>"),
        (
            '<div class="row"><input><button>Go</button></div>',
            '<div class="row">\n  <input>\n  <button>Go</button>\n</div>',
        ),
        ('<span class="row"><b>a</b><b>b</b></span>', '<span class="row">\n<b>a</b>\n<b>b</b>\n</span>'),
    ]
    assert all(same_code.pages(a, b, sheet) for a, b in changed), [p for p in changed if not same_code.pages(*p, sheet)]
    assert not any(same_code.pages(a, b, sheet) for a, b in same), [
        (p, same_code.pages(*p, sheet)) for p in same if same_code.pages(*p, sheet)
    ]
    assert same_code.pages(*same[4]) and same_code.pages(
        *same[5]
    )  # without the sheet nothing is known about a label or a row
    tight = (
        '<!doctype html><html><head><title>T</title></head><body><div class="row"><input id="a"><button>Go</button></div>'
        "<div><input><button>Stay</button></div><ul></ul><p>"
        + "word "
        * 40
        + '<b>end</b></p><div class="row">own words<b>b</b></div>'
        "<textarea>a\n  b</textarea><label>Name</label><input></body></html>"
    )
    out = format_html.layout(tight, sheet)
    assert not same_code.pages(tight, out, sheet) and format_html.layout(out, sheet) == out
    assert (
        '\n  <div class="row">\n    <input id="a">\n    <button>Go</button>\n  </div>\n' in out
        and "\n  <div><input><button>Stay</button></div>\n" in out
        and "\n  <ul></ul>\n" in out
        and " word\n    word " in out
        and '\n  <div class="row">own words<b>b</b></div>\n' in out
        and "\n  <textarea>a\n  b</textarea>\n" in out
        and "\n  <label>Name</label>\n  <input>\n" in out
        and max(map(len, out.split("\n"))) <= 120
    )
    print("  noticed", len(changed), "changes, passed", len(same), "layouts")


T = {"scripts": scripts, "sheets": sheets, "drawn": drawn, "pages": pages}
for n in sys.argv[1:] or T:
    T[n]()
    print(n, "ok", flush=True)
