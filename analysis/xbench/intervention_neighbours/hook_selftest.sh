#!/bin/bash
# End-to-end check of the hook as Claude Code will call it: JSON on stdin, exit code, message on stderr.
# Uses a tiny synthetic repo; no API, no agent.
set -u
H=$(cd "$(dirname "$0")" && pwd); HOOK=$H/../../../featurebench/harness/instruments/neighbours_hook.py
T=$(mktemp -d); mkdir -p $T/repo/pkg $T/repo/tests $T/state1 $T/state2
printf 'from pkg import b\n' > $T/repo/pkg/a.py
printf 'import pkg.c\n' > $T/repo/pkg/b.py
printf 'X = 1\n' > $T/repo/pkg/c.py
printf '' > $T/repo/pkg/__init__.py
printf 'from pkg import a\n' > $T/repo/tests/test_a.py
python3 -I $HOOK build $T/repo $T/graph.json
export NB_GRAPH=$T/graph.json NB_ROOT=$T/repo
ok=1
# variant 'first' (PreToolUse): a read must pass, the first edit of pkg/b.py must be held back (exit 2) once
r=$(echo '{"tool_name":"Bash","tool_input":{"command":"sed -n 1,5p pkg/b.py"},"cwd":"'$T/repo'"}' | NB_STATE=$T/state1 python3 -I $HOOK hook 2>&1); e=$?
[ $e = 0 ] || { echo "FAIL first: read was blocked ($e)"; ok=0; }
r=$(echo '{"tool_name":"Bash","tool_input":{"command":"python - <<EOF\nopen(\"pkg/b.py\",\"w\").write(\"import pkg.c\\n\")\nEOF"},"cwd":"'$T/repo'"}' | NB_STATE=$T/state1 python3 -I $HOOK hook 2>&1); e=$?
[ $e = 2 ] && echo "$r" | grep -q 'pkg/a.py' && echo "$r" | grep -q 'pkg/c.py' && ! echo "$r" | grep -q 'tests/' || { echo "FAIL first: edit not held or wrong list ($e): $r"; ok=0; }
r=$(echo '{"tool_name":"Edit","tool_input":{"file_path":"'$T/repo'/pkg/b.py"},"cwd":"'$T/repo'"}' | NB_STATE=$T/state1 python3 -I $HOOK hook 2>&1); e=$?
[ $e = 0 ] || { echo "FAIL first: fired twice ($e)"; ok=0; }
# variant 'each' (PostToolUse): edit of pkg/a.py -> note lists pkg/b.py; later edit of pkg/b.py -> lists pkg/c.py only (a.py already edited)
r=$(echo '{"tool_name":"Edit","tool_input":{"file_path":"'$T/repo'/pkg/a.py"},"cwd":"'$T/repo'"}' | NB_STATE=$T/state2 python3 -I $HOOK hook each 2>&1); e=$?
[ $e = 2 ] && echo "$r" | grep -q 'pkg/b.py' || { echo "FAIL each 1 ($e): $r"; ok=0; }
r=$(echo '{"tool_name":"Bash","tool_input":{"command":"cd pkg; sed -i s/1/2/ b.py"},"cwd":"'$T/repo'"}' | NB_STATE=$T/state2 python3 -I $HOOK hook each 2>&1); e=$?
[ $e = 2 ] && echo "$r" | grep -q 'pkg/c.py' && ! echo "$r" | grep -q 'pkg/a.py' || { echo "FAIL each 2 ($e): $r"; ok=0; }
r=$(echo '{"tool_name":"Edit","tool_input":{"file_path":"'$T/repo'/pkg/a.py"},"cwd":"'$T/repo'"}' | NB_STATE=$T/state2 python3 -I $HOOK hook each 2>&1); e=$?
[ $e = 0 ] || { echo "FAIL each 3: repeated edit noted ($e)"; ok=0; }
# combined arm (shared state): pre holds the first edit of pkg/b.py; the post note for that same edit adds nothing new (a.py, c.py already listed)
mkdir -p $T/state3
r=$(echo '{"tool_name":"Edit","tool_input":{"file_path":"'$T/repo'/pkg/b.py"},"cwd":"'$T/repo'"}' | NB_STATE=$T/state3 python3 -I $HOOK hook 2>&1); e=$?
[ $e = 2 ] || { echo "FAIL combined pre ($e)"; ok=0; }
r=$(echo '{"tool_name":"Edit","tool_input":{"file_path":"'$T/repo'/pkg/b.py"},"cwd":"'$T/repo'"}' | NB_STATE=$T/state3 python3 -I $HOOK hook each 2>&1); e=$?
[ $e = 0 ] || { echo "FAIL combined post repeated the list ($e): $r"; ok=0; }
rm -rf $T
[ $ok = 1 ] && echo "SELFTEST PASS" || echo "SELFTEST FAIL"
