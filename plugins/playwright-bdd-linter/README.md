# Playwright BDD Linter

A Claude Code plugin that lints **Playwright (sync API) + pytest-bdd** test code *as Claude
writes it*. It's a `PostToolUse` hook: after every `Write`/`Edit`, it scans the file and, if
it finds an anti-pattern, feeds the findings back to Claude so they get fixed in the same
session — no separate lint step, no CI round-trip.

## What it flags

| Rule | Triggers on | Why |
|------|-------------|-----|
| `sync-api` | `async def`, `await` | Playwright sync API only — async breaks the sync fixture/driver model |
| `no-sleep` | `time.sleep(...)` | Use Playwright waits (`expect`, `wait_for_*`, `wait_for_load_state`) — sleeps are flaky and slow |
| `hardcode-url` | `"http(s)://..."` literals in code | URLs belong in config, not test/page code |
| `hardcode-secret` | `password=/token=/secret=` string literals | Credentials belong in env vars / config |
| `scenario-type` | a `.feature` Scenario with no `@smoke`/`@regression` | Every scenario must declare its suite |
| `scenario-layer` | a Scenario with no `@ui`/`@api`/`@db` | Every scenario must declare its layer |

## Built to stay quiet

A linter that nags on unrelated files gets uninstalled. This one:
- only scans `.py` and `.feature` files;
- for Python, **only lints files that look like Playwright/pytest automation** — under
  `tests/`, `step_definitions/`, `page_objects/`, `fixtures/`, named `test_*.py` /
  `*_steps.py` / `*_page.py` / `conftest.py`, or importing `playwright` / `pytest_bdd`;
- **warns, never blocks** — the edit already happened; findings are advisory;
- **fails open** — any unexpected error exits silently rather than disrupting your work.

## Install

```
/plugin marketplace add aravindsurfing/playwright-bdd-linter
/plugin install playwright-bdd-linter@playwright-bdd-linter
```

(Replace the marketplace path with wherever you publish this repo.)

Once installed it runs automatically. Pairs naturally with
[`playwright-bdd-scaffolder`](https://github.com/aravindsurfing/playwright-bdd-scaffolder) — scaffold a project, then keep it clean.

## Test the linter standalone

```bash
echo '{"tool_input":{"file_path":"tests/step_definitions/foo_steps.py"}}' \
  | python3 hooks/lint.py
```

Exit code `2` with stderr findings means violations were found; exit `0` means clean.

## License

MIT
