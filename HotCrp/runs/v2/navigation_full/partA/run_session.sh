#!/usr/bin/env bash
# Run one blind `claude -p` session.
#   run_session.sh <session_dir> <input_file> [schema_file]
# The session runs from <session_dir> (an empty folder outside the repo), gets <input_file> on stdin
# (task prompt + line-numbered transcript), has NO tools (--tools ""), loads no settings, CLAUDE.md,
# memory, plugins or MCP servers (--safe-mode --setting-sources "" --strict-mcp-config), and uses a
# neutral replacement system prompt, so it sees nothing but the prompt and that one transcript.
# Output: <session_dir>/out.json (the --output-format json result, which carries cost). Retries up to 3 times
# if the call fails, the JSON does not parse, or (with a schema) no structured output comes back.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)   # this folder, as a Git Bash path (/c/...)
D="$1"; IN="$2"; SCHEMA="${3:-}"
mkdir -p "$D"; cd "$D" || exit 1
SYS="${SYS_OVERRIDE:-You are a careful reader of logs of software work sessions. Answer only from the text you are given.}"
for attempt in 1 2 3; do
  if [ -n "$SCHEMA" ]; then
    claude -p --model claude-opus-5-5 --tools "" --safe-mode --setting-sources "" --strict-mcp-config \
      --no-session-persistence --system-prompt "$SYS" --output-format json \
      --json-schema "$(cat "$SCHEMA")" < "$IN" > out.tmp 2> err.txt
  else
    claude -p --model claude-opus-5-5 --tools "" --safe-mode --setting-sources "" --strict-mcp-config \
      --no-session-persistence --system-prompt "$SYS" --output-format json < "$IN" > out.tmp 2> err.txt
  fi
  if MSYS_NO_PATHCONV=1 wsl -e python3 "/mnt$HERE/check_out.py" "/mnt$PWD/out.tmp" ${SCHEMA:+schema} 2>>err.txt; then
    mv out.tmp out.json; echo "ok $D attempt $attempt"; exit 0
  fi
  cp out.tmp "fail_attempt$attempt.json" 2>/dev/null
  sleep 20
done
echo "FAILED $D"; exit 1
