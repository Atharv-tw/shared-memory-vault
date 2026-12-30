# Connect agents and map projects

Use this when onboarding a new Vault or connecting an existing one. A request to connect a named agent and workspace authorizes installing the Vault startup instructions for that scope. Ask only for choices that remain unclear. A project the user adds is logged automatically unless they ask for logging only on request, so tell them that when you add one. Connecting an agent doesn't add any project.

## Save the mappings

1. Use only projects the user identifies. When they say “this project,” resolve the current workspace root, using the local Git root if present. Use the name the user supplied, or the existing Vault project that clearly matches. If creating a new project and the user gave no name, use the workspace name. For each additional project, use its selected workspace root or remote and matching Vault note. Do not search unrelated folders. Create the note and index link if needed.
2. In the Vault's `Profile.md` under `## Project mappings`, record one linked row per project and workspace identity. Store the absolute, resolved root when available. For Git projects, record the specified remote or the unambiguous default remote from local configuration if useful for other clones. Store only host and repository path or a credential-free remote on a single line. Use the same normalized host and repository path for common HTTPS and SSH forms, omitting a trailing `.git`. Preserve any other mappings and existing manual entries. If the Vault already uses a different mapping format, preserve it and add the equivalent fields there.
3. Set a new row to `automatic`. Use `on request` where the user asks for that or turns automatic logging off. When adding a project, remove its folder from `## Skipped folders` if it is there. Reuse matching rows on rerun and retain their existing logging mode unless the user changes it. If the same workspace is already mapped to a different note or remote identity is ambiguous, resolve the ambiguity before changing the mapping. Verify the project link resolves to the intended note inside the Vault.

The starter table uses these columns:

| Vault project | Workspace root | Git remote | Work logging |
| --- | --- | --- | --- |
| [Website Refresh](entities/projects/website-refresh.md) | `/example/work/website` | `example.com/team/website` | automatic |

## Install startup instructions

- Connect the user's current agent when identified, plus any other agents they ask to connect. Honor a project-only request. When personal scope is authorized, prefer personal startup instructions so the Vault path stays out of team repositories. For Codex, use `AGENTS.md` in its configured Codex home (default `~/.codex`), or the existing active non-empty `AGENTS.override.md` when it takes precedence. For Claude Code, use `CLAUDE.md` in its configured user directory (default `~/.claude`). Only edit paths the environment permits and the user has authorized.
- If a personal file is unavailable, use a supported project startup file in the approved workspace when the user accepts that scope. For Codex, update the selected root `AGENTS.md` or its existing active `AGENTS.override.md`. Preserve any configured fallback file used at that directory by updating it instead of shadowing it. For Claude Code, use an unscoped project rule at `.claude/rules/shared-memory-vault.md`, which loads alongside existing project instructions. Keep a personal path out of a tracked or shared file unless the user explicitly authorizes including it there. For OpenCode and Antigravity, see below. For another client, use its startup file only if the effective location is known. Use the provider's file permission or approval flow if needed.
- For OpenCode, use `~/.config/opencode/AGENTS.md`. Some versions fall back to `~/.claude/CLAUDE.md` when that file doesn't exist, and creating it turns the fallback off. If you create it while the user has a `~/.claude/CLAUDE.md` of their own, tell them. OpenCode asks before it touches files outside the project, so the user approves the Vault folder when asked.
- For Antigravity (`agy`), use `~/.gemini/config/AGENTS.md`, or the user's existing `~/.gemini/GEMINI.md`. It also asks before using files outside the project.
- A local model has to run inside an agent that can edit files, such as OpenCode with Ollama. Connect that agent.
- Read the target first. Append one marked block, or update the single existing Vault block in place. Preserve all surrounding instructions. Check the client's visible, applicable startup instructions in the chosen scopes for an existing Vault connection. Reuse a working connection to this Vault when it already covers the requested scope. If an active instruction points to a different Vault or the target has multiple managed blocks, resolve the conflict before writing. Do not change client settings, permissions, Git tracking, or remotes to make the instructions load. Do not publish the user's setup files.
- Copy the block below word for word and change only the Vault path, using the actual local absolute path. Don't shorten or reword it: other agents have only this text to tell them what the Vault is. For the project fallback, the same wording applies. A global block covers the user's existing and future mappings. A project-local block must be installed for each selected workspace that needs it.

```markdown
<!-- shared-memory-vault:start -->
## Shared Memory Vault

My long-term memory is a folder of Markdown notes at `<absolute Vault path>`. I call it my Vault, and all my agents share it. It holds who I am and how I like to work (`Profile.md`), my standing rules for agents (`Rules.md`), a list of every note (`Index.md`), and one note per project with its decisions, goals and work log (`entities/projects/`). `AGENTS.md` in that folder explains how to read and update it.

When I ask you to remember, recall, log or review something, or a task depends on my background or past decisions, open the Vault's `AGENTS.md` and follow it. Open only the notes the task needs.

In every session where you work on files:

1. **Before you start**, open the Vault's `Rules.md` and follow the active rules scoped `everywhere`. They apply in every folder, connected or not. Then look for the current folder in the Project mappings table of the Vault's `Profile.md`. Use the most specific workspace root that contains it. If no root matches, use a unique configured Git remote, comparing credential-free host and repository paths.
2. **If it matches**, read the Vault's `AGENTS.md` and follow it, including the rules scoped to that project. When the row says `automatic`, log substantive completed work in the linked project note before your final reply. When it says `on request`, log only if I ask. If the match is ambiguous, don't log.
3. **If nothing matches**, do my task first. Then, if this is a Git repository or another ongoing project, end your final reply with this question: *This folder isn't in your Vault yet. Add it as "<folder name>" and log finished work there?* Leave the question out if `Profile.md` lists the folder under Skipped folders. When I answer, follow "Add a new project" in the Vault's `AGENTS.md`.
4. **If you can't reach the Vault** when something should be saved, tell me what is still pending.
<!-- shared-memory-vault:end -->
```

## Copy the skill to the other agents

The startup block covers daily use. Setup, imports, full reviews and the logging check need the skill itself, so give each agent you connect its own copy. Naming an agent to connect authorizes this copy.

| Agent | Skill folder |
| --- | --- |
| Codex, OpenCode, Antigravity | `~/.agents/skills/shared-memory-vault` |
| Claude Code | `shared-memory-vault` under `skills/` in its configured user directory (default `~/.claude`) |

1. Copy this skill's whole folder, the one holding `SKILL.md`, to the folder for each agent the user named. Agents that share a folder need one copy. Skip an agent that can already load the skill from another folder, so it isn't listed twice. Copy only to agents the user named.
2. If the target already exists, compare the two. Leave an identical copy alone. If they differ, say so and ask before replacing it.
3. Compare the new copy with the original. If the write is blocked, don't work around it: give the user the copy command to run in their own terminal.

For any other client, copy the skill only if you know where it loads skills from. Copies don't update themselves. When the user updates the skill, offer to update the other copies too.

## Update a Vault from an earlier version

If the Vault has no `Rules.md`, or its `AGENTS.md` has no `## Add a new project` or `## Keep facts traceable` section, offer to update it. Add `Rules.md` from `assets/starter/` if missing, link it and a `## Reviews` heading in `Index.md`, add `## Goals` and `## Skipped folders` to `Profile.md`, keep every mapping's logging mode as it is, and bring the new sections of the starter `AGENTS.md` into the Vault's copy without losing the user's own changes. Leave existing notes as they are: earlier facts and decisions stay valid without an ID, links or a `By:` name, and facts get an ID when they next change or a new decision relies on them. Never guess which facts an old decision used. If the logging check is connected, the user runs the `connect` command again to update it.

## Add Vault access and the logging check

Startup instructions alone have two gaps: the Vault usually sits outside the project, so writes can be blocked or need approval, and an agent can forget to log. For Claude Code and Codex, `scripts/vault.py` closes both. It needs Python 3.9 or later. For another client, skip this section.

1. Preview the change. Use this skill's absolute script path. Leave out `--project` for personal settings, which cover every mapped project, or pass the project root to limit it to one Claude Code project.

   ```bash
   python3 "<skill path>/scripts/vault.py" connect --vault "<Vault path>" --agent claude
   ```

2. Explain what the preview does. It lets the agent edit files in the Vault without asking each time. It also runs a local check when a session starts and when the agent is about to finish. The check has no network access of its own, and it runs outside the agent's sandbox.
3. Give the user the same command with `--apply` to run in their own terminal. Do not run it for them unless they ask you to after seeing the preview. It backs up each settings file it changes.
4. For Codex, use `--agent codex` with personal settings. The user must then open Codex, run `/hooks`, and approve the two new entries. Until then Codex skips them. If the script says to add the Vault to `writable_roots` by hand, pass that on.

At the start of a session, the check tells the agent which project is mapped and shows the rules that apply, its five latest entries, its open goals and any facts in dispute. In a folder that isn't connected, it reminds the agent to offer to add it. It tells the user when a new rule has appeared. Before the agent finishes, if project files or the current commit changed and neither the project note nor today's daily note did, it asks once for an entry or a reason to skip it. It never asks for `on request` or unmapped projects.

To undo it, use `disconnect` with the same options. To see what a folder matches, use `status --vault "<Vault path>" --project "<folder>"`.

## Finish

Verify the written block, path, and project note link. Tell the user which files were installed, where the skill was copied, and which scopes or agents remain pending. Startup instructions apply when the client loads them in a new session with access to the same Vault. If supported and available, verify from a fresh session with a read-only prompt asking which project and logging mode are active. If the platform cannot edit its startup instructions, provide the filled block and the exact target file as a fallback. Never claim the client was connected until its startup instructions are in place.
