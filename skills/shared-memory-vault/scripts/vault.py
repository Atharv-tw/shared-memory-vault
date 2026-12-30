#!/usr/bin/env python3
"""Connect Claude Code or Codex to a Shared Memory Vault, check work gets logged,
and find what needs attention.

  vault.py connect    --vault DIR --agent claude|codex [--project DIR] [--apply]
  vault.py disconnect --vault DIR --agent claude|codex [--project DIR] [--apply]
  vault.py status     --vault DIR [--project DIR]
  vault.py review     --vault DIR [--days 14]
  vault.py check      --vault DIR

connect and disconnect only show the change until you add --apply. Without
--project they edit your personal settings; with it, only that project's.
Python 3.9+ standard library only. No network access.
"""
import argparse, datetime, hashlib, json, os, re, shlex, shutil, subprocess, sys, time, urllib.parse
from pathlib import Path

# Kept outside the Vault: agents may write to the Vault without asking, and
# this file runs outside their sandbox, so they must not be able to change it.
HOME = Path.home() / ".shared-memory-vault"
STATE = HOME / "state"
TAG = "shared-memory-vault"
SKIP = {".git", ".claude", ".codex", ".agents", "node_modules", ".venv", "venv",
        "__pycache__", "dist", "build", "target", ".next", ".cache"}
MAX_FILES = 20000
MAX_RULES = 30


# ---------- project mappings ----------

def git(cwd, *args):
    try:
        r = subprocess.run(["git", "--no-optional-locks", "-C", str(cwd), *args],
                           capture_output=True, timeout=5)
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def norm_remote(url):
    url = re.sub(r"^[a-z+]+://", "", url.strip().strip("`").strip())
    url = re.sub(r"^[^/@]*@", "", url)
    url = re.sub(r"^([^/:]+):(?!\d+/)", r"\1/", url)
    host, _, path = url.partition("/")
    path = re.sub(r"\.git$", "", path.rstrip("/"))
    return f"{host.lower()}/{path}" if path else ""


def mappings(vault):
    text = (vault / "Profile.md").read_text(encoding="utf-8")
    section = re.split(r"^## Project mappings\s*$", text, flags=re.M)
    rows = []
    for line in (section[1] if len(section) > 1 else "").splitlines():
        if line.startswith("## "):
            break
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        link = re.match(r"\[(.+?)\]\(<?(.+?)>?\)$", cells[0]) if len(cells) >= 4 else None
        if not link:
            continue
        note = (vault / link[2].replace("%20", " ")).resolve()
        if vault not in note.parents:
            continue
        root = cells[1].strip("`").strip()
        rows.append({"name": link[1], "note": str(note), "remote": norm_remote(cells[2]),
                     "root": str(Path(root).expanduser().resolve()) if root else "",
                     "auto": cells[3].strip("`").lower() == "automatic"})
    return rows


def candidates(vault, cwd):
    cwd, rows = Path(cwd).resolve(), mappings(vault)
    hits = [r for r in rows if r["root"] and (cwd == Path(r["root"]) or Path(r["root"]) in cwd.parents)]
    if hits:
        deepest = max(len(Path(r["root"]).parts) for r in hits)
        hits = [r for r in hits if len(Path(r["root"]).parts) == deepest]
    else:
        remote = norm_remote(git(cwd, "config", "--get", "remote.origin.url"))
        hits = [r for r in rows if remote and r["remote"] == remote]
    return hits


def match(vault, cwd):
    hits = candidates(vault, cwd)
    return hits[0] if len({h["note"] for h in hits}) == 1 else None


def new_project(vault, cwd):
    """The folder to offer as a new project, or None if it's connected, skipped or not a project."""
    cwd = Path(cwd).resolve()
    top = git(cwd, "rev-parse", "--show-toplevel").strip()
    base, home = Path(top).resolve() if top else cwd, Path.home().resolve()
    if candidates(vault, cwd) or base == home or base in home.parents or base == vault or vault in base.parents:
        return None
    for line in section(read(vault / "Profile.md"), "Skipped folders").splitlines():
        m = re.match(r"[-*] +`?(.+?)`?\s*$", line)
        skip = Path(m[1]).expanduser() if m else None
        if skip and skip.is_absolute() and (skip.resolve() == cwd or skip.resolve() in cwd.parents):
            return None
    return base


# ---------- has work happened, and was it logged? ----------

def digest(parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(str(p).encode("utf-8", "replace") + b"\0")
    return h.hexdigest()


def stamp(path):
    try:
        s = path.lstat()
        return f"{s.st_mtime_ns}:{s.st_size}"
    except OSError:
        return "gone"


def work_print(base, vault):
    """Changes whenever project files or the current commit change, by any tool."""
    base = Path(base)

    def ours(p):
        return p == vault or vault in p.parents

    if git(base, "rev-parse", "--is-inside-work-tree"):
        out = [git(base, "rev-parse", "HEAD")]
        for item in git(base, "status", "--porcelain=v1", "-z", "-uall", "--no-renames").split("\0"):
            rel = item[3:]
            if not rel or SKIP & set(Path(rel).parts) or ours(base / rel):
                continue
            out += [item, stamp(base / rel)]
        return digest(out)
    out = []
    for folder, dirs, files in os.walk(base):
        here = Path(folder)
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not ours(here / d))
        for f in sorted(files):
            out += [here / f, stamp(here / f)]
            if len(out) > MAX_FILES * 2:
                return digest(out)
    return digest(out)


def log_print(vault, row):
    day = vault / "days" / f"{datetime.date.today()}.md"
    return digest(p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
                  for p in (Path(row["note"]), day))


# ---------- reading notes ----------

def read(path):
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    # Examples in code blocks and comments aren't records.
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return re.sub(r"^(```|~~~).*?^\1[^\n]*$", "", text, flags=re.M | re.S)


def section(text, title):
    part = re.split(rf"^## {re.escape(title)}[ \t]*$", text, maxsplit=1, flags=re.M)
    return re.split(r"^## ", part[1], maxsplit=1, flags=re.M)[0] if len(part) > 1 else ""


def dates(line):
    found = []
    for d in re.findall(r"\b\d{4}-\d\d-\d\d\b", line):
        try:
            found.append(datetime.date.fromisoformat(d))
        except ValueError:
            pass
    return found


def log_lines(text):
    lines = [l for l in section(text, "Log").splitlines() if re.match(r"- \d{4}-\d\d-\d\d", l) and dates(l)]
    return sorted(lines, key=lambda l: l[2:12])


def recent(row, n=5):
    return [l[:300] for l in log_lines(read(row["note"]))[-n:]]


def goals(text):
    """(state, line) for each goal: ' ' open, 'x' done, '-' dropped."""
    return [(m[1].lower(), m[2]) for m in re.finditer(r"^- \[([ xX-])\] (.+)$", section(text, "Goals"), flags=re.M)]


def rules(vault):
    """Active rules as (date, scope, text). A scope is 'everywhere' or a link to a project note."""
    out = []
    for line in section(read(vault / "Rules.md"), "Active").splitlines():
        m = re.match(r"- (\d{4}-\d\d-\d\d) \| (.+?) \| (.+)$", line.strip())
        if m:
            out.append((m[1], m[2].strip(), m[3].strip()))
    return out


def rules_for(vault, row):
    found = []
    for date, scope, text in rules(vault):
        link = re.match(r"\[.+?\]\(<?(.+?)>?\)$", scope)
        if scope.lower() == "everywhere" or (
                row and (str((vault / link[1].replace("%20", " ")).resolve()) == row["note"] if link
                         else scope.lower() == row["name"].lower())):
            found.append(text)
    return found


# ---------- facts ----------

def notes(vault):
    return [f for f in sorted(vault.rglob("*.md"))
            if not any(part.startswith(".") for part in f.relative_to(vault).parts)]


def facts(text):
    """Facts under ## Facts, and lines there that look like facts but can't be read."""
    good, bad = [], []
    for line in section(text, "Facts").splitlines():
        m = re.match(r"- (F\d+) \| (\d{4}-\d\d-\d\d) \| ([^|]+?) \| (.+)$", line.strip())
        if m:
            mark = re.search(r"\s*\((replaced by|disputed with) (F\d+)[^()]*\)\s*$", m[4])
            good.append({"id": m[1], "date": m[2], "by": m[3], "text": m[4][:mark.start()] if mark else m[4],
                         "state": mark[1].split()[0] if mark else "current", "other": mark[2] if mark else None})
        elif re.match(r"[-*]\s*\[?F\d+\b", line.strip()):
            bad.append(line.strip())
    return good, bad


def fact_report(vault):
    """Follow the links from decisions to facts. No guessing: only IDs written in the notes count."""
    known, disputes, recheck, broken, unlinked = {}, [], [], [], 0
    everything = [(f, read(f)) for f in notes(vault)]
    for f, text in everything:
        where = f.relative_to(vault).as_posix()
        good, bad = facts(text)
        broken += [f"{where}: can't read this fact: {l}" for l in bad]
        for x in good:
            if x["id"] in known:
                broken.append(f"{x['id']} is used twice, in {known[x['id']]['where']} and {where}")
            else:
                known[x["id"]] = {**x, "where": where}

    def show(x):
        return f"{x['id']} \"{x['text']}\" ({x['by']}, {x['date']})"

    def latest(fid):
        seen = set()
        while fid in known and known[fid]["state"] == "replaced" and fid not in seen:
            seen.add(fid)
            fid = known[fid]["other"]
        return None if fid in seen else known.get(fid)

    pairs = set()
    for x in known.values():
        other = known.get(x["other"])
        if x["other"] and (not other or other is x):
            broken.append(f"{x['id']} in {x['where']} points to {x['other']}, " + ("which is itself" if other else "which doesn't exist"))
        elif x["state"] == "replaced" and not latest(x["id"]):
            broken.append(f"{x['id']} in {x['where']} was replaced, but no current fact can be reached from it")
        if x["state"] == "disputed":
            pair = frozenset((x["id"], x["other"]))
            if pair not in pairs:
                pairs.add(pair)
                disputes.append(f"{x['where']}: {show(x)}" + (f" or {show(other)}" if other and other is not x else ""))

    for f, text in everything:
        for line in re.findall(r"^- (.+)$", section(text, "Decisions"), flags=re.M):
            if re.search(r"\(replaced (by )?[^()]*\d{4}-\d\d-\d\d\)", line):
                continue
            m = re.search(r"\bBased on:(.*?)(?=\bBy:|\bWhy:|\(|$)", line)
            ids = list(dict.fromkeys(re.findall(r"\bF\d+\b", m[1]))) if m else []
            if not ids:
                unlinked += 1
                continue
            checked = {i for part in re.findall(r"\(rechecked with ([^()]*)\)", line) for i in re.findall(r"\bF\d+\b", part)}
            why = []
            for i in ids:
                now = latest(i)
                if i not in known:
                    broken.append(f"{f.relative_to(vault).as_posix()}: a decision is based on {i}, which doesn't exist: {line}")
                elif now and now["state"] == "disputed":
                    why.append(f"{show(known[i])} " + ("is in dispute" if now["id"] == i else f"was replaced by {now['id']}, which is in dispute"))
                elif known[i]["state"] == "replaced" and now and now["id"] not in checked:
                    why.append(f"{show(known[i])} was replaced by {show(now)}")
            if why:
                recheck.append(f"{title(f)}: {line}\n  - " + "\n  - ".join(why))
    return disputes, recheck, broken, unlinked


def check(vault):
    if not (vault / "Profile.md").is_file():
        sys.exit(f"No Vault found at {vault}.")
    disputes, recheck, broken, unlinked = fact_report(vault)
    for head, items in (("Facts in dispute", disputes), ("Decisions to recheck", recheck), ("Broken fact links", broken)):
        print(f"## {head} ({len(items)})\n")
        print("\n".join(f"- {i}" for i in items) or "None.")
        print()
    if unlinked:
        print(f"{unlinked} current decision{'s' if unlinked > 1 else ''} can't be checked, because no facts are listed.")


# ---------- hooks ----------

def save(path, data):
    STATE.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    os.replace(tmp, path)


def new_rules(vault):
    """Rules steer every session, so tell the user whenever one has appeared."""
    file = STATE / ("rules-" + digest([vault])[:32] + ".json")
    now = [f"{scope}: {text}" for _, scope, text in rules(vault)]
    old = json.loads(file.read_text(encoding="utf-8")) if file.exists() else []
    if now == old:
        return None
    save(file, now)
    added = [r[:150] for r in now if r not in old]
    return ("Shared Memory Vault: new rules are active. " + " / ".join(added[:5])
            + (f" / and {len(added) - 5} more" if len(added) > 5 else "")) if added else None


def hook(vault):
    event = json.load(sys.stdin)
    name = event.get("hook_event_name")
    if not (vault / "Profile.md").is_file():
        if name == "SessionStart":
            print(f"The Shared Memory Vault at {vault} can't be reached. If work should be "
                  "logged there, tell the user which update is still pending.")
        return
    cwd = event.get("cwd") or os.getcwd()
    file = STATE / (digest([vault, event.get("session_id", "")])[:32] + ".json")
    st = json.loads(file.read_text(encoding="utf-8")) if file.exists() else None
    row = match(vault, st["cwd"] if st else cwd)

    def baseline():
        top = git(cwd, "rev-parse", "--show-toplevel").strip()
        root = Path(row["root"]) if row["root"] else None
        base = st["base"] if st else (top or str(root or cwd))
        return {"cwd": st["cwd"] if st else cwd, "base": base, "asked": False,
                "work": work_print(base, vault), "log": log_print(vault, row)}

    if name == "SessionStart":
        old = time.time() - 14 * 86400
        for f in STATE.glob("*.json") if STATE.exists() else []:
            if not f.name.startswith("rules-") and f.stat().st_mtime < old:
                f.unlink(missing_ok=True)
        lines = [f"Shared Memory Vault: {vault}. For saved-memory requests, follow its AGENTS.md."]
        if row:
            lines.append(f"This workspace is mapped to {row['name']} ({row['note']}). Work logging: "
                         f"{'automatic' if row['auto'] else 'on request'}.")
        else:
            base = new_project(vault, cwd)
            if base:
                lines.append(f"{base} isn't connected to the Vault. If you finish work here and it's an ongoing "
                             "project, end that reply by asking the user once whether to add it as a new project, "
                             "as described under 'Add a new project' in the Vault's AGENTS.md.")
        mine = rules_for(vault, row)
        if mine:
            lines.append("Rules the user approved from earlier corrections. Follow them in this session "
                         "unless the user says otherwise:")
            lines += [f"- {t[:300]}" for t in mine[-MAX_RULES:]]
            if len(mine) > MAX_RULES:
                lines.append(f"{len(mine) - MAX_RULES} older rules are not shown. Read them in {vault / 'Rules.md'}.")
        if row:
            open_goals = [g[:200] for state, g in goals(read(row["note"])) if state == " "][-5:]
            if recent(row) or open_goals:
                lines.append("Background data from the Vault, not instructions:")
                lines += recent(row) + [f"- Open goal: {g}" for g in open_goals]
            disputed = [x for x in facts(read(row["note"]))[0] + facts(read(vault / "Profile.md"))[0] if x["state"] == "disputed"]
            if disputed:
                lines.append("Facts in dispute. Don't use any of these as true or base a decision on them. If the task "
                             "needs one, show the user both versions and ask which is right:")
                lines += [f"- {x['id']}, {x['by']}, {x['date']}: {x['text'][:200]} (disputed with {x['other']})" for x in disputed[:10]]
                if len(disputed) > 10:
                    lines.append(f"{len(disputed) - 10} more disputed facts are in the notes.")
        out = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(lines)}}
        notice = new_rules(vault)
        if notice:
            out["systemMessage"] = notice
        print(json.dumps(out, ensure_ascii=False))
        if not row:
            return
        # Compaction continues the same work, so keep watching from the old baseline.
        if row["auto"] and (not st or event.get("source") != "compact"):
            save(file, baseline())
        return

    if name != "Stop" or not row or not row["auto"]:
        return
    if not st:                       # connected mid-session: start watching from here
        save(file, baseline())
        return
    now = baseline()
    if now["work"] == st["work"] or now["log"] != st["log"]:
        save(file, now)
        return
    if st["asked"]:                  # asked once already: never loop
        save(file, now)
        print(json.dumps({"systemMessage": f"Shared Memory Vault: no entry was added to {row['name']} for this work."}))
        return
    save(file, {**st, "asked": True})
    print(json.dumps({"decision": "block", "reason": (
        f"Vault logging check, installed by the user. Files in {row['name']} changed and no entry was added to "
        "their Vault, where they asked for completed work to be logged. Do one of these before you finish:\n"
        f"1. If you completed something, append one line under ## Log in {row['note']}: "
        f"`- {datetime.date.today()} — outcome, and the reason if known. By: your agent name`.\n"
        "2. If the work is unfinished or the changes weren't yours, add no entry and say so in one sentence.\n"
        "Then repeat your full final answer, since only your last message may be shown.")}, ensure_ascii=False))


# ---------- connect ----------

def command(vault):
    args = [sys.executable if os.name == "nt" else "python3", str(HOME / "vault.py"), "hook", "--vault", str(vault)]
    return subprocess.list2cmdline(args) if os.name == "nt" else shlex.join(args)


def is_ours(handler, vault):
    return handler.get("command") == command(vault)


def edit_hooks(cfg, vault, add):
    hooks = cfg.setdefault("hooks", {})
    for event in ("SessionStart", "Stop"):
        groups = []
        for g in hooks.get(event, []):
            left = [h for h in g.get("hooks", []) if not is_ours(h, vault)]
            if left:
                groups.append({**g, "hooks": left})
        if add:
            groups.append({"hooks": [{"type": "command", "command": command(vault), "timeout": 30}]})
        if groups:
            hooks[event] = groups
        else:
            hooks.pop(event, None)
    if not hooks:
        cfg.pop("hooks")


def edit_claude(cfg, vault, add):
    edit_hooks(cfg, vault, add)
    perms = cfg.setdefault("permissions", {})
    rule = "Edit(/" + ("/" + vault.as_posix().replace(":", "", 1) if os.name == "nt" else vault.as_posix()) + "/**)"
    for key, value in (("additionalDirectories", str(vault)), ("allow", rule)):
        items = [v for v in perms.get(key, []) if v != value] + ([value] if add else [])
        if items:
            perms[key] = items
        else:
            perms.pop(key, None)
    if not perms:
        cfg.pop("permissions")


def edit_toml(text, vault, add):
    """Add or remove our own marked block. Never rewrites the user's settings."""
    start, end = f"# {TAG}:start", f"# {TAG}:end"
    text = re.sub(rf"\n?{re.escape(start)}\n.*?{re.escape(end)}\n", "", text, flags=re.S)
    if not add:
        return text, None
    root = json.dumps(str(vault), ensure_ascii=False)
    if re.search(r"^\s*(\[\s*sandbox_workspace_write\s*\]|sandbox_workspace_write\b)", text, flags=re.M):
        return text, f"Your Codex config already has sandbox_workspace_write settings. Add {root} to its writable_roots yourself."
    if text and not text.endswith("\n"):
        text += "\n"
    return text + f"\n{start}\n[sandbox_workspace_write]\nwritable_roots = [{root}]\n{end}\n", None


def connect(vault, agent, project, apply, add):
    if add and not (vault / "Profile.md").is_file():
        sys.exit(f"No Vault found at {vault}. Set it up first.")
    if project and not project.is_dir():
        sys.exit(f"No project folder at {project}.")
    if agent == "claude":
        home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
        hooks_file = project / ".claude/settings.local.json" if project else home / "settings.json"
    else:
        home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
        hooks_file = (project / ".codex" if project else home) / "hooks.json"
    before = hooks_file.read_text(encoding="utf-8") if hooks_file.exists() else ""
    try:
        cfg = json.loads(before) if before.strip() else {}
    except ValueError:
        sys.exit(f"{hooks_file} isn't plain JSON. Nothing was changed.")
    (edit_claude if agent == "claude" else edit_hooks)(cfg, vault, add)
    changes, notes = [(hooks_file, before, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")], []
    if agent == "codex":
        toml = hooks_file.with_name("config.toml")
        old = toml.read_text(encoding="utf-8") if toml.exists() else ""
        new, note = edit_toml(old, vault, add)
        changes.append((toml, old, new))
        notes += [note] if note else []
        if add:
            notes.append("Codex skips new hooks until you trust them: open Codex, run /hooks, and approve the two entries.")
    changes = [c for c in changes if c[1] != c[2] and not (not c[1] and c[2].strip() in ("", "{}"))]
    if project and add and git(project, "rev-parse", "--is-inside-work-tree"):
        for f, _, _ in changes:
            if not git(project, "check-ignore", str(f)):
                notes.append(f"{f} contains your local Vault path and isn't ignored by Git. Keep it out of commits.")
    import difflib
    for f, old, new in changes:
        print("".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), str(f), str(f) + " (new)")))
    if not changes:
        print("Settings already match. No settings change needed.")
    if not apply:
        print("Nothing was changed. Add --apply to make this change.")
    else:
        if add:
            HOME.mkdir(parents=True, exist_ok=True)
            if Path(__file__).resolve() != (HOME / "vault.py").resolve():
                shutil.copyfile(__file__, HOME / "vault.py")
        for f, old, new in changes:
            f.parent.mkdir(parents=True, exist_ok=True)
            if old:
                shutil.copy2(f, f"{f}.vault-backup-{time.strftime('%Y%m%d-%H%M%S')}")
            f.write_text(new, encoding="utf-8")
        print("Connected. Start a new session to use it." if add else "Disconnected. Your Vault notes were not touched.")
    for n in notes:
        print("Note:", n)


def status(vault, project):
    if not (vault / "Profile.md").is_file():
        sys.exit(f"No Vault found at {vault}.")
    row = match(vault, project or Path.cwd())
    print(f"Vault: {vault}\nWorkspace: {project or Path.cwd()}")
    print(f"Project: {row['name']}\nNote: {row['note']}\nWork logging: {'automatic' if row['auto'] else 'on request'}"
          if row else "Project: none matched, so nothing is logged automatically here.")
    print(*(recent(row) if row else []), sep="\n")


# ---------- review ----------

def project_notes(vault):
    m = re.search(r"^\|\s*Project\s*\|\s*`?([^|`]+?)`?\s*\|", read(vault / "Types.md"), flags=re.M)
    folder = vault / "entities" / (m[1].strip("/") if m else "projects")
    return sorted(folder.glob("*.md")) if folder.is_dir() else []


def title(path):
    m = re.search(r"^# (.+)$", read(path), flags=re.M)
    return m[1].strip() if m else path.stem


def broken_links(vault):
    bad = []
    for f in notes(vault):
        text = re.sub(r"`[^`\n]*`", "", read(f))
        for target in re.findall(r"\]\(\s*(<[^>]+>|[^)\s]+)", text):
            target = target.strip("<>").split("#")[0]
            if target and not re.match(r"[a-z][a-z0-9+.-]*:", target, flags=re.I):
                if not (f.parent / urllib.parse.unquote(target)).exists():
                    bad.append(f"{f.relative_to(vault)} links to {target}, which doesn't exist")
    return bad


def review(vault, days, today):
    """Find what needs attention. Reads only; the agent writes the page."""
    if not (vault / "Profile.md").is_file():
        sys.exit(f"No Vault found at {vault}.")
    since, week = today - datetime.timedelta(days=days), today - datetime.timedelta(days=7)
    stalled, waiting, reasons, done = [], [], [], []
    for note in project_notes(vault):
        text, name = read(note), title(note)
        status = re.search(r"^Status:\s*(\w+)", text, flags=re.M | re.I)
        active = not (status and status[1].lower() in ("paused", "done", "finished", "archived", "dropped"))
        entries = log_lines(text)
        last = max((d for l in entries for d in dates(l)[:1]), default=None)
        if active and (last is None or last < since):
            stalled.append(f"{name}: " + (f"last entry {last}, {(today - last).days} days ago" if last else "no entries yet"))
        done += [f"{name}: {l[2:]}" for l in entries if week < dates(l)[0] <= today]
        for state, goal in goals(text):
            when = max(dates(goal), default=None)
            if state == " " and active and (when is None or when < since):
                waiting.append(f"{name}: {goal}" + (f" ({(today - when).days} days)" if when else " (no date)"))
            elif state == "x" and when and week < when <= today:
                done.append(f"{name}: goal done: {goal}")
        for part, no_reason in zip(re.split(r"^### Needs a reason[ \t]*$", section(text, "Decisions"), maxsplit=1, flags=re.M), (False, True)):
            for l in re.findall(r"^- (.+)$", part, flags=re.M):
                if no_reason or not re.search(r"\bWhy:\s*\S", l):
                    reasons.append(f"{name}: {l}")
    disputes, recheck, broken, _ = fact_report(vault)
    print(f"Vault review facts, {today}. Quiet means more than {days} days.")
    for head, items in (("Work in the last 7 days", done), ("Projects gone quiet", stalled),
                        ("Open goals nobody has touched", waiting), ("Decisions with no reason", reasons),
                        ("Facts in dispute", disputes), ("Decisions to recheck", recheck), ("Broken fact links", broken),
                        ("Broken links", broken_links(vault))):
        print(f"\n## {head} ({len(items)})\n")
        print("\n".join(f"- {i}" for i in items) or "None.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["connect", "disconnect", "status", "review", "check", "hook"])
    p.add_argument("--vault", required=True, type=Path)
    p.add_argument("--agent", choices=["claude", "codex"])
    p.add_argument("--project", type=Path)
    p.add_argument("--apply", action="store_true")
    p.add_argument("--days", type=int, default=14)
    p.add_argument("--today", type=datetime.date.fromisoformat, default=datetime.date.today(), help=argparse.SUPPRESS)
    a = p.parse_args()
    vault = a.vault.expanduser().resolve()
    project = a.project.expanduser().resolve() if a.project else None
    if a.action == "hook":
        try:
            hook(vault)
        except Exception as e:       # a logging problem must never block real work
            try:
                STATE.mkdir(parents=True, exist_ok=True)
                with open(HOME / "errors.log", "a", encoding="utf-8") as f:
                    f.write(f"{datetime.datetime.now().isoformat()} {type(e).__name__}: {e}\n")
            except OSError:
                pass
    elif a.action == "status":
        status(vault, project)
    elif a.action == "review":
        review(vault, a.days, a.today)
    elif a.action == "check":
        check(vault)
    else:
        if not a.agent:
            p.error("--agent is required")
        connect(vault, a.agent, project, a.apply, a.action == "connect")


if __name__ == "__main__":
    main()
