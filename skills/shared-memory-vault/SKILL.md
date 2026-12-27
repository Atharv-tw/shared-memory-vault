---
name: shared-memory-vault
description: Set up or use a shared Markdown Vault across agents. Use to save a correction as a lasting rule, record or recall project work, decisions and goals, review stalled projects and open decisions, import an existing CLAUDE.md or AGENTS.md, connect an agent, add a project so its work is logged, or add an entity type.
---

# Shared Memory Vault

Use the same user-selected Vault across workspaces. During normal use, locate it from the user's prompt or agent instructions, or use the current directory if it is a Vault containing the starter `AGENTS.md`, `Index.md`, and `Types.md` or their established equivalents. If the location is missing or ambiguous, ask which folder to use. Open that Vault's `AGENTS.md` for the read, write, and entity rules.

For a new Vault, use [onboarding](references/onboarding.md). For an existing Vault, use [project setup](references/project-setup.md) to connect agents, add project mappings, change automatic logging, or remove a connection. To bring in what the user already wrote for their agents, use [import](references/import.md). To find what has stalled or been forgotten, use [review](references/review.md). Read only the Vault notes needed for the request. A request to recall context does not authorize a write. If the Vault is unavailable, tell the user and report any pending update so it can be applied later.

## Logging check

`scripts/vault.py` gives an agent write access to the Vault, shows it the user's rules when a session starts, and checks for a missed log entry before it finishes work in an automatic project. Setup turns it on by default for Claude Code and Codex. It changes the user's agent settings, so say what it changes and wait for their reply before applying it, and leave it off if they say no. See [project setup](references/project-setup.md).

## First use

Say “Set up my Vault.” The agent asks a few questions the user can skip, creates the notes, connects itself and the current project, turns on the logging check in Claude Code or Codex unless they say no, and logs completed work there from then on. In a new project, the agent offers to add it after the first task. To save a correction, say “Remember that as a rule.” To see what has stalled, say “Review my Vault.” To try a custom type, say “Add a Course type and create a note for Intro to Ceramics.”
