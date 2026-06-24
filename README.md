# playwright-bdd-linter (Claude Code marketplace)

A single-plugin Claude Code marketplace that lints **Playwright (sync API) + pytest-bdd**
test code on every edit and feeds the findings back to Claude.

## Install

```
/plugin marketplace add aravindsurfing/playwright-bdd-linter
/plugin install playwright-bdd-linter@playwright-bdd-linter
```

> Update the marketplace path above to the GitHub repo you publish this to.

It runs automatically after install — no command to invoke.

## What's in here

```
.claude-plugin/marketplace.json          marketplace manifest
plugins/playwright-bdd-linter/
  .claude-plugin/plugin.json             plugin manifest
  hooks/hooks.json                       PostToolUse hook registration
  hooks/lint.py                          the linter
  README.md                              plugin docs
```

See [`plugins/playwright-bdd-linter/README.md`](plugins/playwright-bdd-linter/README.md)
for the rules and design notes.

## License

MIT
