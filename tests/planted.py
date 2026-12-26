"""A sample Vault with six planted problems, and near misses that must not be reported."""
import shutil, sys
from pathlib import Path
STARTER = Path(__file__).resolve().parents[1] / "skills/shared-memory-vault/assets/starter"
PROBLEMS = ["Harbor: last entry 2026-11-01", "Quill: no entries yet", "Publish the docs site", "Dropped the Windows build", "Use one font everywhere", "entities/people/pat.md"]
def build(v):
    shutil.copytree(STARTER, v, dirs_exist_ok=True); p = v / "entities/projects"; p.mkdir(parents=True); (v / "entities/people").mkdir()
    (p / "harbor.md").write_text("# Harbor\n\nType: Project\n\n## Decisions\n\n- 2026-10-30 — Use SQLite. Why: no server to run.\n\n### Needs a reason\n\n- 2026-10-31 — Dropped the Windows build.\n\n## Log\n\n- 2026-11-01 — Finished the outline.\n")
    (p / "quill.md").write_text("# Quill\n\nType: Project\n\n## Overview\n\nA pen shop site.\n\n## Log\n")
    (p / "lantern.md").write_text("# Lantern\n\nType: Project\n\n## Decisions\n\n- 2026-12-01 — Use one font everywhere.\n- 2026-12-02 — Ship weekly. Why: smaller releases are easier to undo.\n\n## Goals\n\n- [ ] 2026-11-10 — Publish the docs site\n- [ ] 2026-12-24 — Add search\n- [x] 2026-11-01 — Pick a name (done 2026-12-23)\n- [-] 2026-10-01 — Print edition (dropped 2026-10-20)\n\n## Log\n\n- 2026-12-24 — Finished the menu.\n")
    (p / "old-shed.md").write_text("# Old Shed\n\nType: Project\nStatus: paused\n\n## Goals\n\n- [ ] 2026-05-01 — Paint it\n\n## Log\n\n- 2026-05-01 — Started.\n")
    i = v / "Index.md"; i.write_text(i.read_text().replace("## Projects\n", "## Projects\n\n- [Harbor](entities/projects/harbor.md)\n- [Quill](entities/projects/quill.md)\n- [Lantern](entities/projects/lantern.md)\n- [Old Shed](entities/projects/old-shed.md)\n").replace("## People\n", "## People\n\n- [Pat](entities/people/pat.md)\n"))
    return v
if __name__ == "__main__": build(Path(sys.argv[1]))
