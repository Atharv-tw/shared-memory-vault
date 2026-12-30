import json, os, subprocess, sys, tempfile, time, unittest
from pathlib import Path
SCRIPT = Path(__file__).resolve().parents[1] / "skills/shared-memory-vault/scripts/vault.py"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPT.parent))
import vault as V

class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        self.d = Path(self.t.name).resolve(); self.home = self.d / "home"; self.home.mkdir()
        self.v = self.d / "my vault"; (self.v / "entities/projects").mkdir(parents=True)
        self.note = self.v / "entities/projects/harbor.md"
        self.note.write_text("# Harbor\n\n## Log\n\n- 2026-01-02 — Started.\n")
        self.p = self.d / "harbor"; self.p.mkdir(); (self.p / "a.py").write_text("x=1\n")
        self.map(f"| [Harbor](entities/projects/harbor.md) | `{self.p}` | | automatic |")
        self.env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "CODEX_HOME")} | {"HOME": str(self.home)}
    def map(self, *rows):
        (self.v / "Profile.md").write_text("# Profile\n\n## Project mappings\n\n| Vault project | Workspace root | Git remote | Work logging |\n| --- | --- | --- | --- |\n" + "\n".join(rows) + "\n")
    def git(self, *a, cwd=None):
        subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.com", *a], cwd=cwd or self.p, check=True, capture_output=True)
    def hook(self, name, cwd=None, sid="s1", **kw):
        r = subprocess.run([sys.executable, str(SCRIPT), "hook", "--vault", str(self.v)], text=True, capture_output=True, env=self.env,
                           input=json.dumps({"hook_event_name": name, "session_id": sid, "cwd": str(cwd or self.p), **kw}))
        self.assertEqual(r.returncode, 0, r.stderr); self.assertFalse((self.home / ".shared-memory-vault/errors.log").exists())
        return r.stdout
    def stop(self, **kw):
        o = self.hook("Stop", **kw); return json.loads(o) if o else {}
    def cli(self, *a):
        return subprocess.run([sys.executable, str(SCRIPT), *a, "--vault", str(self.v)], text=True, capture_output=True, env=self.env)

class Hook(Base):
    def work(self, text="x=2\n"): (self.p / "a.py").write_text(text + "#" * (time.time_ns() % 97))
    def test_asks_once_then_lets_go(self):
        self.hook("SessionStart", source="startup"); self.work()
        self.assertEqual(self.stop()["decision"], "block")
        self.assertIn("systemMessage", self.stop()); self.assertEqual(self.stop(), {})
    def test_quiet_when_logged(self):
        self.hook("SessionStart", source="startup"); self.work()
        self.note.write_text(self.note.read_text() + "- 2026-12-26 — Did it.\n"); self.assertEqual(self.stop(), {})
    def test_logged_after_asking(self):
        self.hook("SessionStart", source="startup"); self.work(); self.stop()
        self.note.write_text(self.note.read_text() + "- 2026-12-26 — Did it.\n"); self.assertEqual(self.stop(), {})
        self.work("y=3333\n"); self.assertEqual(self.stop()["decision"], "block")
    def test_quiet_when_nothing_changed(self):
        self.hook("SessionStart", source="startup"); self.assertEqual(self.stop(), {})
    def test_on_request_and_unmapped_never_ask(self):
        self.map(f"| [Harbor](entities/projects/harbor.md) | `{self.p}` | | on request |")
        self.assertIn("on request", self.hook("SessionStart", source="startup")); self.work(); self.assertEqual(self.stop(), {})
        other = self.d / "harbor-two"; other.mkdir(); self.assertNotIn("mapped", self.hook("SessionStart", cwd=other, sid="s2"))
    def test_git_commit_counts_and_tool_folders_do_not(self):
        self.git("init", "-q"); self.git("add", "-A"); self.git("commit", "-qm", "1"); self.hook("SessionStart", source="startup")
        (self.p / ".claude").mkdir(); (self.p / ".claude/settings.local.json").write_text("{}"); self.assertEqual(self.stop(), {})
        self.work(); self.git("commit", "-qam", "2"); self.assertEqual(self.stop()["decision"], "block")
    def test_already_dirty_file_edited_again(self):
        self.git("init", "-q"); self.git("add", "-A"); self.git("commit", "-qm", "1"); self.work("dirty\n")
        self.hook("SessionStart", source="startup"); self.assertEqual(self.stop(), {})
        self.work("dirtier now\n"); self.assertEqual(self.stop()["decision"], "block")
    def test_cd_during_session(self):
        self.hook("SessionStart", source="startup"); self.work()
        self.assertEqual(self.stop(cwd=self.d)["decision"], "block")
    def test_vault_inside_project_is_ignored(self):
        inner = self.p / "vault"; self.v.rename(inner); self.v = inner; self.note = inner / "entities/projects/harbor.md"
        self.hook("SessionStart", source="startup"); (inner / "other.md").write_text("x"); self.assertEqual(self.stop(), {})
    def test_compaction_keeps_baseline(self):
        self.hook("SessionStart", source="startup"); self.work(); self.hook("SessionStart", source="compact")
        self.assertEqual(self.stop()["decision"], "block")
    def test_context_has_recent_entries(self):
        self.assertIn("2026-01-02 — Started.", self.hook("SessionStart", source="startup"))
    def test_missing_vault_never_blocks(self):
        self.v.rename(self.d / "gone"); self.assertIn("can't be reached", self.hook("SessionStart")); self.assertEqual(self.hook("Stop"), "")
    def test_large_folder_is_quick(self):
        for i in range(60):
            (self.p / f"d{i}").mkdir()
            for j in range(100): (self.p / f"d{i}/{j}").write_text("x")
        self.hook("SessionStart", source="startup"); t = time.time(); self.stop(); self.assertLess(time.time() - t, 3)

class Rules(Base):
    def rules(self, active, replaced=""): (self.v / "Rules.md").write_text(f"# Rules\n\n## Active\n\n{active}\n\n## Replaced\n\n{replaced}\n")
    def start(self, **kw):
        o = json.loads(self.hook("SessionStart", source="startup", **kw)); return o["hookSpecificOutput"]["additionalContext"], o.get("systemMessage")
    def test_scopes(self):
        self.rules("- 2026-12-26 | everywhere | Rule A\n- 2026-12-26 | [Harbor](entities/projects/harbor.md) | Rule B\n- 2026-12-26 | [Other](entities/projects/other.md) | Rule C\nnot a rule", "- 2026-01-01 | everywhere | Rule D (replaced 2026-12-26)")
        c, _ = self.start(); self.assertIn("Rule A", c); self.assertIn("Rule B", c); self.assertNotIn("Rule C", c); self.assertNotIn("Rule D", c)
        o = self.d / "elsewhere"; o.mkdir(); c, _ = self.start(cwd=o, sid="s9"); self.assertIn("Rule A", c); self.assertNotIn("Rule B", c)
    def test_user_told_once_about_new_rules(self):
        self.assertIsNone(self.start()[1]); self.rules("- 2026-12-26 | everywhere | Rule A"); self.assertIn("Rule A", self.start()[1]); self.assertIsNone(self.start()[1])
        self.rules(""); self.assertIsNone(self.start()[1])
    def test_starter_has_no_rules_and_no_file_is_fine(self):
        self.assertNotIn("Rules the user approved", self.start()[0])
        (self.v / "Rules.md").write_text((SCRIPT.parents[1] / "assets/starter/Rules.md").read_text()); self.assertNotIn("Rules the user approved", self.start()[0])
    def test_many_rules_are_capped(self):
        self.rules("\n".join(f"- 2026-12-26 | everywhere | R{i} " + "x" * 500 for i in range(50))); c, _ = self.start()
        self.assertIn("20 older rules", c); self.assertIn("R49 ", c); self.assertLess(len(c), 12000)
    def test_open_goals_shown_done_hidden(self):
        self.note.write_text(self.note.read_text() + "\n## Goals\n\n- [ ] 2026-01-01 — Open one\n- [x] 2026-01-01 — Done one\n"); c, _ = self.start(); self.assertIn("Open one", c); self.assertNotIn("Done one", c)

class Review(Base):
    def setUp(self):
        super().setUp(); import planted; self.planted = planted; self.pv = planted.build(self.d / "pv")
    def run_review(self, *a):
        r = subprocess.run([sys.executable, str(SCRIPT), "review", "--vault", str(self.pv), "--today", "2026-12-26", *a], text=True, capture_output=True, env=self.env); self.assertEqual(r.returncode, 0, r.stderr); return r.stdout
    def test_six_found_nothing_false(self):
        before = {f: f.read_bytes() for f in self.pv.rglob("*.md")}; o = self.run_review()
        for p in self.planted.PROBLEMS: self.assertIn(p, o)
        problems = o.split("## Projects gone quiet")[1]; self.assertEqual(problems.count("\n- "), 6, o); self.assertNotIn("Old Shed", o)
        self.assertIn("Finished the menu", o); self.assertIn("Pick a name", o); self.assertEqual(before, {f: f.read_bytes() for f in self.pv.rglob("*.md")})
    def test_code_examples_ignored(self):
        (self.pv / "notes.md").write_text("`[a](no.md)`\n\n```\n[b](no.md)\n```\n[c](https://x.y) [d](#top) [e](my%20file.md) [f](<my file.md>)\n"); (self.pv / "my file.md").write_text("x"); self.assertNotIn("no.md", self.run_review()); self.assertNotIn("my file", self.run_review())
    def test_days_option(self): self.assertNotIn("Harbor: last entry", self.run_review("--days", "90"))
    def test_starter_is_clean(self):
        import shutil; shutil.rmtree(self.pv); shutil.copytree(self.planted.STARTER, self.pv); o = self.run_review(); self.assertEqual(o.count("None."), 8, o)

class Facts(Base):
    F = "- F1 | 2026-12-28 | claude-code | Invoice 7 payment: $100"
    def put(self, facts, decisions, note=None):
        (note or self.note).write_text(f"# Harbor\n\n## Facts\n\n{facts}\n\n## Decisions\n\n{decisions}\n\n## Log\n\n- 2026-01-02 — Started.\n")
    def check(self):
        r = self.cli("check"); self.assertEqual(r.returncode, 0, r.stderr); return r.stdout
    def count(self, disputes, recheck, broken):
        o = self.check(); [self.assertIn(f"## {h} ({n})", o) for h, n in (("Facts in dispute", disputes), ("Decisions to recheck", recheck), ("Broken fact links", broken))]; return o
    def test_100_decisions_on_a_corrected_payment(self):
        old = "\n".join(f"- 2026-12-28 — Choice number {i}. Why: it fits. Based on: F1. By: codex" for i in range(100))
        self.put(self.F + " (replaced by F2, 2026-12-30)\n- F2 | 2026-12-30 | codex | Invoice 7 payment: $60\n- F3 | 2026-12-30 | codex | Rent: $5",
                 old + "\n- 2026-12-30 — New one. Why: x. Based on: F2. By: codex\n- 2026-12-30 — Other. Why: x. Based on: F3\n- 2026-12-30 — Taste. Why: I like it.")
        before = self.note.read_bytes(); o = self.count(0, 100, 0); self.assertIn("$60\" (codex, 2026-12-30)", o); self.assertNotIn("New one", o); self.assertNotIn("Other", o)
        self.assertIn("1 current decision can't be checked", o); self.assertEqual(before, self.note.read_bytes())
    def test_dispute_is_one_item_and_flags_decisions(self):
        self.put(self.F + " (disputed with F2, 2026-12-30)\n- F2 | 2026-12-30 | codex | Invoice 7 payment: $60 (disputed with F1, 2026-12-30)", "- 2026-12-28 — Cut costs. Why: x. Based on: F1. By: codex")
        self.assertIn("is in dispute", self.count(1, 1, 0))
        c = json.loads(self.hook("SessionStart", source="startup"))["hookSpecificOutput"]["additionalContext"]; self.assertIn("Facts in dispute", c); self.assertIn("$100", c); self.assertIn("$60", c)
    def test_no_dispute_text_when_there_is_none(self):
        self.put(self.F, ""); self.assertNotIn("dispute", self.hook("SessionStart", source="startup"))
    def test_chain_and_recheck(self):
        f = self.F + " (replaced by F2, 2026-12-29)\n- F2 | 2026-12-29 | codex | Payment: $60 (replaced by F3, 2026-12-30)\n- F3 | 2026-12-30 | codex | Payment: $55"
        d = "- 2026-12-28 — Cut costs. Why: x. Based on: F1. By: codex"
        self.put(f, d); self.assertIn("$55", self.count(0, 1, 0)); self.put(f, d + " (rechecked with F2, 2026-12-29)"); self.count(0, 1, 0)
        self.put(f, d + " (rechecked with F3, 2026-12-30)"); self.count(0, 0, 0); self.put(f, d + " (replaced 2026-12-30)"); self.count(0, 0, 0)
    def test_link_across_notes(self):
        self.put(self.F + " (replaced by F2, 2026-12-30)\n- F2 | 2026-12-30 | codex | $60", ""); o = self.note.with_name("lantern.md"); self.put("", "- 2026-12-28 — Pause ads. Why: x. Based on: F1", o); self.count(0, 1, 0)
    def test_broken_ids(self):
        self.put(f"{self.F}\n{self.F}\n- F3 | yesterday | Payment\n- F4 | 2026-12-30 | codex | A (replaced by F9, 2026-12-30)\n- F5 | 2026-12-30 | codex | B (replaced by F6, 2026-12-30)\n- F6 | 2026-12-30 | codex | C (replaced by F5, 2026-12-30)", "- 2026-12-28 — X. Why: y. Based on: F77")
        o = self.count(0, 0, 6)
        for t in ("used twice", "can't read", "F9, which doesn't exist", "based on F77", "no current fact"): self.assertIn(t, o)
    def test_earlier_notes_and_examples_still_work(self):
        self.put("", "- 2026-12-28 — Use SQLite. Why: no server to run.\n\n```\n- 2026-12-28 — X. Based on: F99\n```"); self.count(0, 0, 0)
    def test_starter_has_nothing_to_report(self):
        import shutil; shutil.rmtree(self.v); shutil.copytree(SCRIPT.parents[1] / "assets/starter", self.v); self.count(0, 0, 0)

class Match(Base):
    def test_most_specific_and_whole_components(self):
        sub = self.p / "sub"; sub.mkdir()
        self.map(f"| [Harbor](entities/projects/harbor.md) | `{self.p}` | | automatic |", f"| [Sub](entities/projects/sub.md) | `{sub}` | | on request |")
        self.assertEqual(V.match(self.v, sub)["name"], "Sub"); self.assertEqual(V.match(self.v, self.p)["name"], "Harbor")
        self.assertIsNone(V.match(self.v, self.d / "harbor-old"))
    def test_remote_forms(self):
        for u in ("https://github.com/A/b.git", "git@github.com:A/b.git", "ssh://git@github.com/A/b", "https://tok:x@GitHub.com/A/b/"):
            self.assertEqual(V.norm_remote(u), "github.com/A/b")
    def test_remote_match_and_ambiguity(self):
        c = self.d / "clone"; c.mkdir(); self.git("init", "-q", cwd=c); self.git("remote", "add", "origin", "git@github.com:A/b.git", cwd=c)
        r = "| [{0}](entities/projects/{0}.md) | | `github.com/A/b` | automatic |"
        self.map(r.format("one")); self.assertEqual(V.match(self.v, c)["name"], "one")
        self.map(r.format("one"), r.format("two")); self.assertIsNone(V.match(self.v, c))
    def test_note_outside_vault_rejected(self):
        self.map(f"| [X](../../etc/x.md) | `{self.p}` | | automatic |"); self.assertIsNone(V.match(self.v, self.p))

class NewProject(Base):
    def ctx(self, cwd, sid="n1"): return json.loads(self.hook("SessionStart", cwd=cwd, sid=sid, source="startup"))["hookSpecificOutput"]["additionalContext"]
    def profile(self, extra): f = self.v / "Profile.md"; f.write_text(f.read_text() + extra)
    def test_offered_only_when_unconnected(self):
        o = self.d / "lantern"; o.mkdir(); c = self.ctx(o); self.assertIn(f"{o} isn't connected", c); self.assertNotIn("isn't connected", self.ctx(self.p))
    def test_git_root_is_offered_from_a_subfolder(self):
        o = self.d / "lantern"; (o / "src").mkdir(parents=True); self.git("init", "-q", cwd=o); self.assertIn(f"{o} isn't connected", self.ctx(o / "src"))
    def test_skipped_folder_and_children(self):
        o = self.d / "lantern"; (o / "src").mkdir(parents=True); near = self.d / "lantern-two"; near.mkdir()
        self.profile(f"\n## Skipped folders\n\nAgents don't offer to add these folders.\n\n- `{o}`\n")
        self.assertNotIn("isn't connected", self.ctx(o)); self.assertNotIn("isn't connected", self.ctx(o / "src")); self.assertIn("isn't connected", self.ctx(near))
    def test_never_home_above_home_or_vault(self):
        for p in (self.home, self.d, self.v, self.v / "entities"): self.assertNotIn("isn't connected", self.ctx(p))
    def test_ambiguous_match_is_not_offered(self):
        c = self.d / "clone"; c.mkdir(); self.git("init", "-q", cwd=c); self.git("remote", "add", "origin", "git@github.com:A/b.git", cwd=c)
        r = "| [{0}](entities/projects/{0}.md) | | `github.com/A/b` | automatic |"; self.map(r.format("one"), r.format("two")); self.assertNotIn("isn't connected", self.ctx(c))
    def test_unconnected_never_blocks(self):
        o = self.d / "lantern"; o.mkdir(); self.ctx(o); (o / "a").write_text("x"); self.assertEqual(self.stop(cwd=o, sid="n1"), {})

class Connect(Base):
    def test_claude_round_trip(self):
        f = self.home / ".claude/settings.json"; f.parent.mkdir()
        orig = {"model": "opus", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "mine"}]}]}, "permissions": {"allow": ["Bash(ls)"], "deny": ["Read(.env)"]}}
        f.write_text(json.dumps(orig))
        self.cli("connect", "--agent", "claude"); self.assertEqual(json.loads(f.read_text()), orig)
        for _ in range(2): self.assertEqual(self.cli("connect", "--agent", "claude", "--apply").returncode, 0)
        c = json.loads(f.read_text()); self.assertEqual(len(c["hooks"]["Stop"]), 2); self.assertEqual(c["permissions"]["deny"], ["Read(.env)"])
        self.assertEqual(c["permissions"]["additionalDirectories"], [str(self.v)]); self.assertIn(f"Edit(/{self.v}/**)", c["permissions"]["allow"])
        self.assertTrue(list(f.parent.glob("*.vault-backup-*")))
        self.cli("disconnect", "--agent", "claude", "--apply"); self.assertEqual(json.loads(f.read_text()), orig)
    def test_codex_round_trip_and_conflict(self):
        try: import tomllib
        except ImportError: self.skipTest('needs Python 3.11 to read TOML')
        f = self.home / ".codex/config.toml"; f.parent.mkdir(); f.write_text('model = "m" # keep\n[projects."/a"]\ntrust_level = "trusted"\n')
        orig = f.read_text(); self.cli("connect", "--agent", "codex", "--apply"); self.cli("connect", "--agent", "codex", "--apply")
        self.assertEqual(tomllib.loads(f.read_text())["sandbox_workspace_write"]["writable_roots"], [str(self.v)])
        self.cli("disconnect", "--agent", "codex", "--apply"); self.assertEqual(f.read_text(), orig)
        own = orig + '[sandbox_workspace_write]\nnetwork_access = false\n'; f.write_text(own)
        self.assertIn("yourself", self.cli("connect", "--agent", "codex", "--apply").stdout); self.assertEqual(f.read_text(), own)
    def test_bad_json_untouched(self):
        f = self.home / ".claude/settings.json"; f.parent.mkdir(); f.write_text("{ // c\n}")
        self.assertNotEqual(self.cli("connect", "--agent", "claude", "--apply").returncode, 0); self.assertEqual(f.read_text(), "{ // c\n}")
    def test_project_scope_warns_if_tracked(self):
        self.git("init", "-q"); r = self.cli("connect", "--agent", "claude", "--project", str(self.p), "--apply")
        self.assertIn("isn't ignored", r.stdout); self.assertTrue((self.p / ".claude/settings.local.json").exists()); self.assertFalse((self.home / ".claude").exists())
    def test_status(self): self.assertIn("automatic", self.cli("status", "--project", str(self.p)).stdout)

if __name__ == "__main__": unittest.main()
