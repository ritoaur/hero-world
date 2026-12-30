#!/usr/bin/env bash
# Every test, all at once, each group in a process of its own; about a minute. tools/test.sh eras night  runs only those suites.
cd "$(dirname "$0")/.." || exit 1
out=$(mktemp -d); want=" $* "
# a group may take 110 seconds; on a machine busy with other work, as many times longer as it is overbooked (at most 6 times)
limit=${LIMIT:-$(python3 -B -c "import sys; sys.path[:0] = ['tests']; import root; print(int(110 * root.patience()))")}
had=1; [ -e atlas.json ] || { had=0; python3 -B -m heroworld.atlas.worldgen > /dev/null; }      # the tests need a map; one made only for them does not stay (see the end)
run() { # suite, group
  if [ "$want" != "  " ] && [[ "$want" != *" $1 "* ]]; then return; fi
  ( python3 -B -c "
import faulthandler, runpy, sys
faulthandler.dump_traceback_later($limit, exit=True); sys.path[:0] = ['.', 'tests']
sys.argv = ['tests/test_$1.py'] + sys.argv[1:]; runpy.run_path('tests/test_$1.py', run_name='__main__')" ${2:+"$2"} > "$out/$1${2:+-$2}.log" 2>&1; echo "exit $?" >> "$out/$1${2:+-$2}.log" ) &
}
for g in moves circles files away web; do run drillbook $g; done
for g in papers sitecheck kept health restart; do run edges $g; done
for g in listed shown save refused page; do run settings $g; done
for s in boss days desk homes husbandry invent ledger mind news purse sites studio sweep tidy; do run $s; done
for g in seen rules village grow survive script real random roam roam-random late; do run world $g; done
for g in meet four apart safe first_age; do run neighbours $g; done
for g in grow stay flee page; do run villagers $g; done
for g in house crew restart village bench calm must play; do run works $g; done
for g in rules patience builds restart page full full2 play play2; do run growth $g; done
for g in ground skills whole second third deeds safe aside gates desk old_look play; do run eras $g; done
for g in rules whole off desk page; do run cataclysm $g; done
for g in dice alone together away broken place page; do run devbox $g; done
for g in hours slots words parts failing sleep woken evening keep page card bell play; do run night $g; done
for g in picks night waits broken ends watch keep voices video page; do run reel $g; done
for g in cut words folder long play ocr fresh; do run scrolls $g; done
for g in list ops packs old things page; do run items $g; done
for g in prompts files again web heroes; do run workdirs $g; done
for g in judged trouble play pull kept page; do run gauges $g; done
for g in words game; do run runes $g; done
for g in files turn called asker off; do run errands $g; done
for g in flow trouble hand helper web; do run study $g; done
for g in scripts sheets drawn pages; do run layout $g; done
wait
bad=0; n=0
for f in "$out"/*.log; do n=$((n+1)); if ! tail -n 1 "$f" | grep -qx "exit 0"; then bad=$((bad+1)); echo "== $(basename "$f" .log)"; tail -n 9 "$f" | cut -c1-600; fi; done
echo "$((n-bad)) of $n fine"
[ $had = 1 ] || rm -f atlas.json      # copied onto a lived game, a starting map would take the place of the real one
[ $bad = 0 ] && [ $n -gt 0 ] && rm -rf "$out"
