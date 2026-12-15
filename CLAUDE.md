# Claude Code

@AGENTS.md

This file contains only Claude Code CLI-specific guidance. Shared policy lives in
`AGENTS.md`; project facts and commands live in `PROJECT.md`.

## Claude-specific configuration

- MCP servers: root `.mcp.json` (kept in parity with `.vscode/mcp.json` and
  `.claude/mcp.json`).
- Settings and hooks: `.claude/settings.json`.
- Agents: `.claude/agents/` (primary agents at the root; bounded workers under
  `subagents/`).
- Rules and skills: `.claude/rules/` and `.claude/skills/`.
- Commands: `.claude/commands/`.

Claude Code reads `CLAUDE.md` and imports `AGENTS.md` above. Do not duplicate the
shared rules here. Validate shared agent configuration with
`uv run python .agents/guard/verify_agent_config.py`.

### Agent profiles

| Agent | Claude definition |
| --- | --- |
| backend-implementer | `.claude/agents/subagents/backend-implementer.md` |
| code-reviewer | `.claude/agents/subagents/code-reviewer.md` |
| codebase-researcher | `.claude/agents/subagents/codebase-researcher.md` |
| contract-iac-lint | `.claude/agents/subagents/contract-iac-lint.md` |
| ddd | `.claude/agents/ddd.md` |
| debug | `.claude/agents/debug.md` |
| deep-thinking | `.claude/agents/deep-thinking.md` |
| devops | `.claude/agents/devops.md` |
| devops-implementer | `.claude/agents/subagents/devops-implementer.md` |
| docs-writer | `.claude/agents/subagents/docs-writer.md` |
| frontend | `.claude/agents/frontend.md` |
| frontend-implementer | `.claude/agents/subagents/frontend-implementer.md` |
| fullstack | `.claude/agents/fullstack.md` |
| modernization | `.claude/agents/modernization.md` |
| orchestrator | `.claude/agents/orchestrator.md` |
| plan-architect | `.claude/agents/subagents/plan-architect.md` |
| planner | `.claude/agents/subagents/planner.md` |
| refactor | `.claude/agents/refactor.md` |
| sdd | `.claude/agents/sdd.md` |
| security-reviewer | `.claude/agents/subagents/security-reviewer.md` |
| solid-review | `.claude/agents/subagents/solid-review.md` |
| tdd | `.claude/agents/tdd.md` |
| test-author | `.claude/agents/subagents/test-author.md` |
| testing | `.claude/agents/testing.md` |

Code intelligence follows the imported `AGENTS.md` policy. Read repository
identity and validation commands from `PROJECT.md`; inspect references with
language-server tools and scoped source searches before changing shared symbols.
