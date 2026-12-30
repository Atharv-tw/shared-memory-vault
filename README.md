<img src="docs/logo.png" alt="" width="88">

# Shared Memory Vault

**One memory your agents share. [See the website](https://atharv-tw.github.io/shared-memory-vault/) or [watch the demo](https://youtu.be/OZ3lWiKP3Gc).**

A free skill that keeps your rules, decisions, goals and finished work in one folder of Markdown files. Your coding agents read it when they start work and add to it as they go. Correct one agent, and every agent you connect can follow the rule.

## What it looks like

You correct your agent:

> The README says "color". Use British spelling in our docs.

It fixes the file, then asks:

> Should I save "Use British spelling in our docs" as a rule for Harbor?

You say yes, and one line goes into `Rules.md`:

```markdown
- 2026-12-26 | everywhere | Use British spelling in our docs.
```

The next session follows it without being told, even when your request uses American spelling.

*From test sessions with a made-up project called Harbor.*

## What it does

| You say | What happens |
| --- | --- |
| "Remember that as a rule." | The correction is saved for one project or all of them. If it conflicts with an older rule, the old one is kept in a Replaced list with the date. |
| "Save to my Vault: we're going with SQLite because there's no server to run." | It's saved as a decision, with your reason. A decision without a reason goes under "Needs a reason". |
| "Save to my Vault: the invoice 7 payment was $60, not $100." | The new amount is saved, the old one stays and is marked replaced, and you're told which decisions relied on it. |
| Nothing. Two facts disagree. | Agents are told to use neither, save no decision based on them, and ask you which is right. |
| "Check my Vault." | You get the facts in dispute and the decisions that relied on a fact that changed. |
| "Save to my Vault: I'd like dark mode later." | It's saved as an open goal. |
| Nothing. You just finish a task. | A dated line goes into that project's note. |
| Nothing. You start work in a new project. | Your agent does the task, then offers to add the project. If you say no, it won't ask about that folder again. |
| "Only log here when I ask." | Automatic logging is turned off for that project. |
| "Review my Vault." | You get one page showing quiet projects, untouched goals, decisions with no reason, facts in dispute and broken links, with up to three questions. |
| "Import what's useful from my CLAUDE.md." | You get a numbered list and choose what to keep. The original file isn't changed. |

## Facts, decisions and conflicts

Each fact that matters gets an ID, a date and the name of the agent that wrote it. Decisions list the facts they relied on:

```markdown
## Facts

- F1 | 2026-12-28 | claude-code | Invoice 7 payment: $100 (replaced by F2, 2026-12-30)
- F2 | 2026-12-30 | codex | Invoice 7 payment: $60

## Decisions

- 2026-12-28 — Order two extra shelves. Why: the invoice 7 payment covers them. Based on: F1. By: claude-code
```

When you correct a fact, the new one takes over at once. When something else disagrees with a fact, such as a file or another agent, both are marked `disputed` until you choose.

Say "Check my Vault", or run the check yourself. It needs Python 3.9 or later, follows the IDs without using an AI model, and only reads your notes. Use the folder you installed the skill in:

```bash
python3 ~/.agents/skills/shared-memory-vault/scripts/vault.py check --vault ~/memory-vault
```

```text
## Decisions to recheck (1)

- Harbor: 2026-12-28 — Order two extra shelves. Why: the invoice 7 payment covers them. Based on: F1. By: claude-code
  - F1 "Invoice 7 payment: $100" (claude-code, 2026-12-28) was replaced by F2 "Invoice 7 payment: $60" (codex, 2026-12-30)
```

It shows which decisions relied on the old fact, not that they're wrong. It can't check a decision that lists no facts, or spot a conflict no agent noticed.

## Install

You need Claude Code, Codex, or another agent that supports [Agent Skills](https://agentskills.io/specification) and can edit files.

```bash
git clone https://github.com/Atharv-tw/shared-memory-vault.git
```

Then add it to the agent you'll start with. Setup can copy it to your other agents.

For Codex, OpenCode or Antigravity (`agy`):

```bash
mkdir -p ~/.agents/skills && cp -r shared-memory-vault/skills/shared-memory-vault ~/.agents/skills/
```

For Claude Code:

```bash
mkdir -p ~/.claude/skills && cp -r shared-memory-vault/skills/shared-memory-vault ~/.claude/skills/
```

Then open a project and tell your agent:

> Set up my Vault.

It asks what to call you, what you do, your goals, how you like agents to work, and which projects and agents to connect. Skip any or all of them. Then it:

1. Creates your Vault at `~/memory-vault`, or in a folder you choose.
2. Connects the current project. Finished work there is logged from then on.
3. Adds a marked block to your agent's own instructions, explaining what your Vault is and where to find it. The rest of the file stays as it is. For Claude Code that file is `~/.claude/CLAUDE.md`.
4. Does the same for each other agent you name, and copies the skill to it. If it isn't allowed to, it gives you the command to run.

Don't put the Vault inside a skills folder. Updating or removing the skill could delete your notes, and other agents wouldn't look there.

### Update from an earlier version

Run `git pull` in the folder you cloned, then the same copy command as above for each agent. Then tell your agent "Update my Vault to the latest version." Your existing notes stay as they are. If you use the logging check, run its `connect` command again with `--apply`.

### Which agents it works with

| Agent | Shared memory | Logging check | Tested in live sessions |
| --- | --- | --- | --- |
| Codex | Yes | Yes | Yes, except its approval screen for the logging check |
| OpenCode | Yes | No | Setup, rules, logging and new projects, with free hosted models |
| Antigravity (`agy`) | Yes | No | Rules, logging and new projects, but not setup |
| Claude Code | Yes | Yes | Not yet |

A local model needs to run inside an agent that can edit files, such as OpenCode with Ollama. That hasn't been tested. Ollama's 4,096-token context was too small for OpenCode to start a task, so raise the context length first.

### Turn on the logging check

This is optional. It works with Codex and Claude Code, and needs Python 3.9 or later. It does three things:

- Lets the agent write to the Vault folder without asking each time.
- Shows each new session the rules that apply to it and any facts in dispute in that project, and tells you when a new rule has appeared.
- Asks the agent once if project files changed and nothing was logged.

Run the command for your agent. It only shows you the settings change:

```bash
python3 ~/.agents/skills/shared-memory-vault/scripts/vault.py connect --vault ~/memory-vault --agent codex
```

```bash
python3 ~/.claude/skills/shared-memory-vault/scripts/vault.py connect --vault ~/memory-vault --agent claude
```

If you're happy with it, run it again with `--apply` at the end. Each settings file it changes is backed up first. In Codex, open `/hooks` afterwards and approve the two new entries, or they won't run.

To remove it, use `disconnect` in place of `connect`. Your notes stay where they are.

## What's in the Vault

```text
memory-vault/
├── AGENTS.md      how agents read and write here
├── Rules.md       corrections you chose to keep
├── Index.md       links to every note
├── Profile.md     about you, your goals, preferences and connected projects
├── Types.md       the kinds of things you track
├── entities/      one note per project, person or anything else
│   └── projects/
│       └── harbor.md   overview, facts, decisions, goals and work log
└── reviews/       pages from "Review my Vault"
```

You can add your own types. "Create a Course type and add Intro to Ceramics" is enough.

## Privacy

- Everything is plain files on your computer. There's no account, server or telemetry, and the script makes no network requests.
- When an agent reads a note, that text goes to the agent's AI provider, like any other file it opens.
- The skill tells agents to keep passwords and keys out of the Vault. That's an instruction, not a guarantee, so check before you share the folder.
- Agents follow `Rules.md` as instructions. Read it now and then, and delete any line you don't want.
- To use it on several machines, sync the folder or keep it in a private Git repository.

## What has been tested

Tested on 26 and 30 December 2026 on Linux, with made-up projects:

| Test | Agents | Result |
| --- | --- | --- |
| New sessions followed a saved rule nobody mentioned | Codex | 10 of 10 |
| The same kind of request with no rule saved | Codex | 0 of 3 |
| Statements sorted into decisions, goals and logs | Codex | 20 of 20 |
| Planted problems found by a review | Codex | 6 of 6, no false reports |
| Used neither of two conflicting facts, and asked which was right | Codex | 4 of 4 |
| Kept the old fact when it was corrected or a dispute was settled, and named the decision to recheck | Codex | 4 of 4 |
| Linked a new decision to the fact behind it | Codex | 2 of 2 |
| Work in a newly added project was logged | Codex, OpenCode, Antigravity | 4 of 4 |
| Offered to add a new project | Codex | 3 of 3 |
| | Antigravity | 2 of 2 |
| | OpenCode, small free models | 4 of 6 |

These are small tests run by the author, whose own Codex instructions were also loaded. Your results may differ.

**Not tested yet:** live sessions in Claude Code, macOS, and Windows. If you try one, please [open an issue](https://github.com/Atharv-tw/shared-memory-vault/issues) and say how it went.

**Known limits:** agents hold back on disputed facts because the Vault tells them to. Plain files can't force them, and the agent's name on a line is whatever that agent wrote. The logging check is a reminder, and the agent still writes the entry. Smaller models follow the instructions less reliably. If your agent doesn't offer to add a project, say "Add this project to my Vault." If two agents work on the same project at once, one agent's entry can satisfy the check for both.

To run the script's tests:

```bash
python3 tests/test_vault.py
```

## Want more than a folder?

[Vault](https://github.com/Atharv-tw/vault-app) is a free app by the same author. It adds a diary, daily planning, and phone and desktop apps. Shared Memory Vault doesn't need it.

## License

[MIT](LICENSE)
