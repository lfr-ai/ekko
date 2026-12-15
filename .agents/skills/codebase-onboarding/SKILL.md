---
name: codebase-onboarding
description: Build or refresh durable repository context. Use when onboarding agents, recovering stale architecture knowledge, updating PROJECT.md or behavior specs, or deciding what belongs in memory versus documentation.
---

# Codebase onboarding for agents

Create the smallest durable context that lets a new agent answer: what is this
project, how is it built, where does behavior live, why was it designed this way,
and how is a safe change verified?

## 1. Discover before writing

- Read root policy files, lockfiles/manifests, Task/package scripts, source roots,
  tests, deployment/container config, env templates, and existing specs/docs.
- Identify the real project shape and package managers from files, not assumptions.
- Use code intelligence to trace representative entry points and execution flows.
- Do not create a document that duplicates an existing source of truth.

## 2. Refresh project facts

Create or update `PROJECT.md` with only stable project-specific facts:
identity/source roots, package managers, architecture layers, ubiquitous language,
spec/data locations, deployment/CI, and validation commands. Add explicit
agent-portability tokens used by the configuration guard.

## 3. Verify source relationships

- Locate definitions and references with language-server navigation or scoped
  source searches.
- Trace representative entry points through callers, boundaries, and tests;
  never describe a call flow from folder names alone.
- After renames or moves, search for stale imports and run affected tests.
- Record stable entry points and validation commands, not generated inventories.

## 4. Specs and design decisions

- Keep behavioral requirements in `docs/specs/` only when living specifications
  add value; do not manufacture specs for behavior that has not been verified.
- Derive baseline specs from tests, API contracts, and observed behavior, then
  review them with the user/domain owner.
- Preserve significant design decisions in focused ADRs or architecture guides
  only when operators/developers need a stable explanation.

## 5. Shared memory

Initialize or refresh root `memories/` with short, committed, provider-neutral
outcomes:

- `project.md`: compact operational state and links to authoritative facts;
- `decisions.md`: durable choices with rationale and evidence;
- `lessons.md`: proven debugging and operational gotchas;
- `handoffs/`: one file per unfinished task/agent to avoid parallel write conflicts.

Memory is not a substitute for committed contracts. Public behavior stays in
specs; project facts stay in `PROJECT.md`; setup stays in focused docs; temporary
work stays in a handoff only while needed. Never store secrets, transcripts,
private reasoning, or speculative conclusions.

## 6. Minimal documentation

README remains purpose + quick start + links. Create focused docs only for setup,
operations, architecture, or migration information that a fresh reader cannot
infer. Prefer one diagram/table over a directory dump; remove stale documents.

Add a root `llms.txt` (start from `.agents/agentic-setup/llms.template.txt`, the
llms.txt standard) as the machine-readable entry index that links to `AGENTS.md`,
`PROJECT.md`, and the knowledge base. Keep it terse — links and one-line
descriptions, not content.

## 7. Verify onboarding context

- A fresh agent can locate entry points, layers, tests, configs, and validation.
- `PROJECT.md`, specs, and `memories/` agree with current code.
- Agent configuration guard and tests covering the relevant scenarios pass.
- No generated inventories, copied repository history, secrets, or AI filler were
  added.
