#!/usr/bin/env python3
"""
Playwright + pytest-bdd linter — PostToolUse hook.

Reads the hook payload from stdin (JSON), inspects the file that was just written or
edited, and flags Playwright/pytest-bdd anti-patterns. Findings are printed to stderr
and the hook exits 2, which feeds them back to Claude so it can fix them in-session.

Design goals:
- NEVER disrupt unrelated work. It only lints files that actually look like Playwright /
  pytest-bdd automation, and on any unexpected error it exits 0 (silent pass).
- Warn, don't block. PostToolUse runs after the edit; this surfaces feedback, it does not
  revert anything.
"""

import json
import os
import re
import sys

MAX_BYTES = 512 * 1024  # don't scan huge/generated files

# --- rule references (kept short; shown to Claude) ---
RULES = {
    "sync-api":   "Playwright sync API only — remove async/await.",
    "no-sleep":   "Avoid time.sleep() — use Playwright waits (expect / wait_for_* / wait_for_load_state).",
    "hardcode-url":  "Don't hardcode URLs — read them from config (ConfigReader) or a fixture.",
    "hardcode-secret": "Don't hardcode credentials — use env vars (${VAR}) / config, not literals.",
    "scenario-type": "Tag every scenario @smoke or @regression.",
    "scenario-layer": "Tag every scenario with a layer: @ui / @api / @db.",
}


def safe_exit_pass():
    sys.exit(0)


def read_payload():
    try:
        raw = sys.stdin.read()
        return json.loads(raw) if raw.strip() else {}
    except Exception:
        return {}


def get_file_path(payload):
    ti = payload.get("tool_input") or {}
    fp = ti.get("file_path") or ti.get("path") or ti.get("filePath")
    return fp


def looks_like_automation_py(path: str, content: str) -> bool:
    p = path.replace("\\", "/")
    base = os.path.basename(p)
    if any(seg in p for seg in ("/tests/", "/step_definitions/", "/page_objects/", "/fixtures/")):
        return True
    if base == "conftest.py" or base.startswith("test_") or base.endswith(("_steps.py", "_page.py")):
        return True
    head = content[:4000]
    return ("playwright" in head) or ("pytest_bdd" in head)


def is_comment(line: str) -> bool:
    return line.lstrip().startswith("#")


def lint_python(content: str):
    findings = []
    has_from_time_sleep = bool(re.search(r"^\s*from\s+time\s+import\s+.*\bsleep\b", content, re.M))
    for i, line in enumerate(content.splitlines(), 1):
        if is_comment(line):
            continue
        stripped = line.strip()

        # sync-api: async def / await
        if re.search(r"^\s*async\s+def\b", line) or re.search(r"(?<![\w.])await\s", line):
            findings.append((i, "sync-api", stripped[:120]))

        # no-sleep
        if re.search(r"\btime\.sleep\s*\(", line) or (has_from_time_sleep and re.search(r"(?<![\w.])sleep\s*\(", line)):
            findings.append((i, "no-sleep", stripped[:120]))

        # hardcoded URL inside a string literal
        if re.search(r"""['"]https?://""", line):
            findings.append((i, "hardcode-url", stripped[:120]))

        # hardcoded secret literal (skip env/config indirections and empty values)
        m = re.search(r"""(?i)\b(password|passwd|secret|token|api[_-]?key)\b\s*[=:]\s*(['"])(.*?)\2""", line)
        if m:
            value = m.group(3).strip()
            if value and "${" not in value and "os.getenv" not in line and "os.environ" not in line:
                findings.append((i, "hardcode-secret", stripped[:120]))
    return findings


def lint_feature(content: str):
    findings = []
    lines = content.splitlines()

    def tags_above(idx):
        tags = set()
        j = idx - 1
        while j >= 0 and lines[j].strip().startswith("@"):
            tags.update(t.lower() for t in lines[j].split() if t.startswith("@"))
            j -= 1
        return tags

    feature_tags = set()
    for i, ln in enumerate(lines):
        if ln.strip().startswith("Feature:"):
            feature_tags = tags_above(i)
            break

    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("Scenario:") or s.startswith("Scenario Outline:"):
            name = s.split(":", 1)[1].strip() if ":" in s else s
            tags = set(feature_tags) | tags_above(i)
            if not (tags & {"@smoke", "@regression"}):
                findings.append((i + 1, "scenario-type", name[:100]))
            if not (tags & {"@ui", "@api", "@db"}):
                findings.append((i + 1, "scenario-layer", name[:100]))
    return findings


def main():
    payload = read_payload()
    path = get_file_path(payload)
    if not path:
        safe_exit_pass()

    ext = os.path.splitext(path)[1].lower()
    if ext not in (".py", ".feature"):
        safe_exit_pass()

    try:
        if os.path.getsize(path) > MAX_BYTES:
            safe_exit_pass()
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
    except Exception:
        safe_exit_pass()

    if ext == ".py":
        if not looks_like_automation_py(path, content):
            safe_exit_pass()
        findings = lint_python(content)
    else:
        findings = lint_feature(content)

    if not findings:
        safe_exit_pass()

    cwd = payload.get("cwd") or os.getcwd()
    try:
        rel = os.path.relpath(path, cwd)
    except Exception:
        rel = path

    lines_out = [f"[playwright-bdd-linter] {len(findings)} issue(s) in {rel} — please fix:"]
    for line_no, rule, ctx in findings:
        lines_out.append(f"  L{line_no} [{rule}] {RULES.get(rule, rule)}")
        if ctx:
            lines_out.append(f"        ↳ {ctx}")
    print("\n".join(lines_out), file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        # A linter must never break the user's workflow.
        sys.exit(0)
