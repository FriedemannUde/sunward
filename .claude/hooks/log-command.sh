#!/bin/sh
# Append the Bash command in a PreToolUse event (stdin) to the command log.
# Always succeeds: a failing log must not block the command.
log_dir="$CLAUDE_PROJECT_DIR/logs"
mkdir -p "$log_dir" &&
  jq -c '{
    ts: (now | todate),
    session_id,
    cwd,
    command: .tool_input.command,
    sandbox_disabled: (.tool_input.dangerouslyDisableSandbox // false)
  }' >>"$log_dir/claude-commands.jsonl"
exit 0
