---
name: shared-memory-vault
description: Set up or use a shared Markdown Vault across agents. Use to save a correction as a lasting rule, record or recall project work, decisions and goals, resolve conflicting facts, find decisions based on a fact that changed, review stalled projects and open decisions, import an existing CLAUDE.md or AGENTS.md, connect an agent, add a project so its work is logged, or add an entity type.
---

# Shared Memory Vault

Use the same user-selected Vault across workspaces. During normal use, locate it from the user's prompt or agent instructions, or use the current directory if it is a Vault containing the starter `AGENTS.md`, `Index.md`, and `Types.md` or their established equivalents. If the location is missing or ambiguous, ask which folder to use. Open that Vault's `AGENTS.md` for the read, write, and entity rules.

For a new Vault, use [onboarding](references/onboarding.md). For an existing Vault, use [project setup](references/project-setup.md) to connect agents, add project mappings, change automatic logging, or remove a connection. To bring in what the user already wrote for their agents, use [import](references/import.md). To find what has stalled or been forgotten, use [review](references/review.md). Read only the Vault notes needed for the request. A request to recall context does not authorize a write. If the Vault is unavailable, tell the user and report any pending update so it can be applied later.

## Facts and conflicts

Each fact that matters has an ID, a date and the agent that wrote it, and decisions list the facts they rely on. When two facts disagree, agents use neither until the user picks one. To list disputes and the decisions affected by a changed fact, run this. It only reads the Vault:

```bash
python3 "<skill path>/scripts/vault.py" check --vault "<Vault path>"
```

Report what it finds without calling a decision wrong: it relied on a fact that changed, so it needs another look. Resolve disputes as described in the Vault's `AGENTS.md`.

## Logging check

`scripts/vault.py` gives an agent write access to the Vault, shows it the user's rules when a session starts, and checks for a missed log entry before it finishes work in an automatic project. It changes the user's agent settings, so show its preview and let the user run the final command. See [project setup](references/project-setup.md).

## First use

Say “Set up my Vault.” The agent asks a few questions the user can skip, creates the notes, connects itself, the other agents they name and the current project, and logs completed work there from then on. In a new project, the agent offers to add it after the first task. To save a correction, say “Remember that as a rule.” To see which decisions a changed fact affects, say “Check my Vault.” To see what has stalled, say “Review my Vault.” To try a custom type, say “Add a Course type and create a note for Intro to Ceramics.”
