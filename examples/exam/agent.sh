#!/bin/bash
# The agent of the exam: Claude Code in the closed box, with the tools to read, edit and run commands, and nothing else: no web, no connectors, no other sessions.
# Everything it did is kept in /srv/exam/logs; the loop gets the last line, with its answer and its usage.
export AGENT_BIN=/srv/exam/claude; mkdir -p /srv/exam/logs; log=/srv/exam/logs/$(date +%m%d-%H%M%S).jsonl
# No attempt finds what an earlier one said.
[ -d /srv/exam/home/.claude/projects ] && mkdir -p /srv/exam/old && mv /srv/exam/home/.claude/projects "/srv/exam/old/$(date +%m%d-%H%M%S)"
python3 "$(dirname "$0")/closed.py" env CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 claude -p --model "${MODEL:-opus}" --verbose --output-format stream-json --strict-mcp-config --tools Bash,Edit,Write,Read,Grep,Glob --allowedTools Bash Edit Write Read Grep Glob > "$log" 2> "$log.err"
status=$?; grep '"type":"result"' "$log" | tail -1; exit $status
