# Onboard a Vault

1. **Pick the folder.** Use the destination the user gives. Otherwise use `~/memory-vault`, one folder in their home that every agent and project can share, and say so. If they ask for a folder inside a skills directory, explain first: updating or removing the skill can delete that folder, other agents don't look there, and Claude Code protects `.claude`. Use it only if they still want it.
2. **Ask who they are.** Send these questions in one message, before creating the notes. Say that any or all can be skipped, and that the answers stay in their Vault. Leave out what they already told you.

   1. What should I call you?
   2. What do you do, or what are you studying?
   3. What are you working towards right now?
   4. How do you like agents to work with you? For example: short answers, ask before big changes.
   5. Which projects should I remember? Names or folders.
   6. Which agents do you use? For example: Claude Code, Codex, OpenCode, Antigravity.

   In the same message, if they use Claude Code or Codex, say this: *Setup also turns on the logging check. It adds two hooks and access to the Vault folder to that agent's settings, and backs the settings up first. The hooks run a small local script, outside the agent's sandbox, when a session starts and before the agent finishes. It makes no network requests. Say "no logging check" to leave it off.*

   Wait for the reply. Save only what they answer, in their words. Never guess an answer, ask again for a skipped one, or ask for passwords, ID numbers or other sensitive details. If they skip everything, carry on.
3. **Create the Vault.** For a new or empty destination, copy `AGENTS.md`, `Index.md`, `Profile.md`, `Rules.md` and `Types.md` from `assets/starter/`. Create type directories as their first entries are added. For a populated folder, read its instructions and control files first. If it already follows a defined Vault layout, use that layout. Otherwise ask whether to add the missing starter files there or use a separate folder. Keep existing files in place, and ask before moving, replacing or converting anything.
4. **Fill it in.** Put answers 1 and 2 under `## About me` in `Profile.md`, answer 3 under `## Goals`, and answer 4 under `## Preferences`. Create one note for each project they named, following the Vault's `AGENTS.md`, and link it in `Index.md`.
5. **Connect.** Use [project setup](project-setup.md) to install the startup instructions for the agents they use, and to map the current project and any other folder they gave. Completed work in a connected project is logged automatically unless the user asks for logging only on request. Tell them this and how to change it. Then turn on the logging check for each Claude Code or Codex they connected, as described there, unless they said no.
6. If the user has a `CLAUDE.md` or `AGENTS.md` of their own, offer to [import](import.md) from it. Don't read personal files for this until they agree.
7. **Finish.** Check that the index links resolve. Report the absolute Vault path, the notes created, each connected project and its logging mode, the startup files actually installed, and whether the logging check is on for each agent. For Codex, tell them it stays inactive until they open `/hooks` and approve both entries. Name any agent or folder that still needs access. Tell them new projects need no setup: their agent offers to add one the first time it works there.
