#!/bin/sh
# Lays all the code out the same way: the Python with ruff (ruff.toml), the page scripts with clang-format (.clang-format), the style
# sheets with tools/format_css.py, the pages with tools/format_html.py (after the sheets: a page's layout leans on its sheet). A file
# is only replaced when tools/same_code.py finds it is still the same code: nothing but spaces and line breaks changed, and in a page
# only those a browser does not draw.     tools/format.sh
set -e
cd "$(dirname "$0")/.."
ruff format -q .
CF=$(command -v clang-format || xcrun --find clang-format)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp static/*.css "$tmp/"  # beside the copy of a page, where its layout looks for them
for f in static/*.js static/*.css static/*.html; do
  new="$tmp/$(basename "$f")"
  cp "$f" "$new"
  case "$f" in
    *.js) "$CF" --style=file:.clang-format -i "$new" ;;
    *.css) python3 tools/format_css.py "$new" ;;
    *.html) cp static/*.css "$tmp/"; python3 tools/format_html.py "$new" ;;
  esac
  python3 tools/same_code.py "$f" "$new" >"$tmp/why" || { cat "$tmp/why"; echo "left as it was: $f"; exit 1; }
  cmp -s "$f" "$new" || { cp "$new" "$f"; echo "laid out: $f"; }
done
