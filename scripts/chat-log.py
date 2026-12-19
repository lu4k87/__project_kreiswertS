"""Write the user's prompts from every AI chat that worked on this project into a Markdown table.

Usage: python3 scripts/chat-log.py   →  CONTENT/chat-log.md (local only, ignored by Git: prompts may hold private links)

Sources: transcripts of Claude Code (~/.claude*/projects, every account), Codex (~/.codex/sessions) and Antigravity
(~/.gemini/antigravity*/brain), plus the lists of the other machines, which ai_dev_workflow_global/bin/chat_sync.py
exchanges through a private repository (never through this public one). A chat counts as one of this project when a
working folder, the pull line of the UserPromptSubmit hook or one of its prompts names the project; then all
its prompts are listed. Claude Code deletes old transcripts (cleanupPeriodDays), so rows already in the file
are kept and a new run only adds rows.
"""
from __future__ import annotations

import json
import re
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT = "kreiswertS"
TZ = ZoneInfo("Europe/Berlin")
HOME = Path.home()
OTHER_MACHINES = HOME / "mk_dev/ai_dev_workflow_global/chats/sessions/prompts" / f"__project_{PROJECT}"
MASK = "***REDACTED***"  # chat_sync.py masks keys and passwords in the exchanged lists
OUT = Path(__file__).resolve().parent.parent / "CONTENT" / "chat-log.md"

# blocks the harness adds to a prompt; the user did not type them
INJECTED = re.compile(
    r"<(browser_instruction|system-reminder|ide_selection|ide_opened_file|ide_diagnostics|command-name|"
    r"command-message|command-args|local-command-stdout|local-command-stderr|local-command-caveat|"
    r"task-notification|user-prompt-submit-hook)>.*?</\1>",
    re.S,
)
PULL = re.compile(rf"Pull · [^\"]*?__project_{PROJECT} [0-9a-f]{{8}}")
USER_REQUEST = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.S)
NOT_TYPED = ("[Request interrupted", "Caveat:", "This session is being continued")
ROW = re.compile(r"^\| \d{4}-\d{2}-\d{2} \| ")


def prompt_text(content: str | list[dict]) -> str:
    """Text the user typed, or '' for tool results and harness messages."""
    if isinstance(content, str):
        parts = [content]
    elif any(c.get("type") == "tool_result" for c in content):
        return ""
    else:
        parts = [c.get("text", "") for c in content if c.get("type") == "text"]
    text = INJECTED.sub("", "\n".join(parts))
    text = re.sub(r'<pasted_content id="[^"]*">', "[pasted text] ", text).replace("</pasted_content>", "").strip()
    return "" if text.startswith(NOT_TYPED) else text


def table_row(timestamp: str, chat: str, text: str) -> str:
    ts = datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone(TZ)
    cell = text.replace("|", "\\|").replace("\r", "").replace("\n", "<br>")
    return f"| {ts:%Y-%m-%d} | {ts:%H:%M} | `{chat[:8]}` | {cell} |"


def read_jsonl(path: Path) -> Iterator[dict]:
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(entry, dict):
            yield entry


def chat_rows(path: Path) -> list[str]:
    """Table rows of one Claude Code transcript, or [] if the chat did not work on the project."""
    related, rows = False, []
    for e in read_jsonl(path):
        related = related or PROJECT in e.get("cwd", "")
        if e.get("isSidechain") or e.get("isMeta") or e.get("isCompactSummary"):
            continue
        if e.get("type") == "attachment":
            a = e.get("attachment") or {}
            related = related or bool(PULL.search(json.dumps(a, ensure_ascii=False)))
            # sent while Claude was still working: stored as an attachment, not as a user message
            if a.get("type") != "queued_command" or (a.get("origin") or {}).get("kind") != "human":
                continue
            text = prompt_text(a.get("prompt", ""))
        elif e.get("type") == "user":
            text = prompt_text(e.get("message", {}).get("content", ""))
        else:
            continue
        if not text:
            continue
        related = related or PROJECT.lower() in text.lower()
        rows.append(table_row(e["timestamp"], e.get("sessionId", ""), text))
    return rows if related else []


def codex_rows(path: Path) -> list[str]:
    related, chat, rows = False, "", []
    for e in read_jsonl(path):
        p = e.get("payload") or {}
        if e.get("type") == "session_meta":
            chat, related = p.get("id", ""), related or PROJECT in p.get("cwd", "")
        elif e.get("type") == "event_msg" and p.get("type") == "user_message" and p.get("message", "").strip():
            related = related or PROJECT.lower() in p["message"].lower()
            rows.append(table_row(e["timestamp"], chat, p["message"].strip()))
    return rows if related else []


def antigravity_rows(path: Path) -> list[str]:
    rows = [
        table_row(e["created_at"], path.parents[2].name, m[1])
        for e in read_jsonl(path)
        if e.get("created_at") and (m := USER_REQUEST.search(str(e.get("content", ""))))
    ]
    return rows if any(PROJECT.lower() in r.lower() for r in rows) else []


def rows_of_other_machines(own: set[str]) -> set[str]:
    """Their rows, without those that are only the masked copy of a row this machine has in full."""
    rows = {l for f in OTHER_MACHINES.glob("*.md") for l in f.read_text(encoding="utf-8").splitlines() if ROW.match(l)}
    masked = {r: re.compile(".*".join(map(re.escape, r.split(MASK)))) for r in rows if MASK in r}
    return {r for r in rows if r not in masked or not any(masked[r].fullmatch(o) for o in own)}


def main() -> None:
    kept = [l for l in OUT.read_text(encoding="utf-8").splitlines() if ROW.match(l)] if OUT.exists() else []
    found = [row for path in HOME.glob(".claude*/projects/*/*.jsonl") for row in chat_rows(path)]
    found += [row for path in HOME.glob(".codex/sessions/**/*.jsonl") for row in codex_rows(path)]
    logs = HOME.glob(".gemini/antigravity*/brain/*/.system_generated/logs/transcript.jsonl")
    found += [row for path in logs for row in antigravity_rows(path)]
    found += rows_of_other_machines(set(kept) | set(found))
    OUT.parent.mkdir(exist_ok=True)
    rows = sorted(set(kept) | set(found))  # set: resumed chats repeat earlier prompts
    OUT.write_text(
        f"# Chat log – {PROJECT}\n\n"
        "Prompts typed by the user in every AI chat that worked on this project, on every machine "
        "(whole chat, so a few prompts concern other topics), oldest first "
        f"({len(rows)} prompts, updated {datetime.now(TZ):%Y-%m-%d %H:%M}). "
        "Chat = first 8 characters of the session ID. Rebuild: `python3 scripts/chat-log.py`.\n\n"
        "| Date | Time | Chat | Prompt |\n|---|---|---|---|\n" + "\n".join(rows) + "\n",
        encoding="utf-8",
    )
    print(f"{OUT}: {len(rows)} prompts ({len(set(found) - set(kept))} new)")


if __name__ == "__main__":
    main()
