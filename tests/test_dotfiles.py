"""Isolated integration checks: python3 -m unittest discover -s tests."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
REFRESH = ROOT / "home/.config/herdr/plugins/git-main-status/refresh.py"


class DotfilesTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.home = self.root / "home"
        self.home.mkdir()
        self.env = {
            "PATH": os.defpath,
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.home / ".config"),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
            "PYTHONDONTWRITEBYTECODE": "1",
        }

    def command(self, *args, cwd=ROOT, check=True):
        result = subprocess.run(
            args, cwd=cwd, env=self.env, text=True, capture_output=True, timeout=30
        )
        if check:
            self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        return result

    def git(self, directory, *args):
        return self.command("git", *args, cwd=directory).stdout.strip()

    def install(self, mode="link", *, check=True):
        stow = shutil.which("stow")
        self.assertIsNotNone(stow, "installer tests require GNU Stow")
        # Restrict the task's PATH so it cannot reach the user's Herdr server.
        bin_dir = self.root / "bin"
        bin_dir.mkdir(exist_ok=True)
        if not (bin_dir / "stow").exists():
            (bin_dir / "stow").symlink_to(stow)
        self.env["PATH"] = f"{bin_dir}:{os.defpath}"
        return self.command("bash", ".mise/install.bash", mode, check=check)

    def test_preview_detects_conflicts_without_writing(self):
        self.install("preview")
        self.assertEqual(list(self.home.iterdir()), [])
        (self.home / ".bashrc").write_text("unmanaged\n")
        self.assertNotEqual(self.install("preview", check=False).returncode, 0)

    def test_setup_uses_linked_profile_before_enabling_plugins(self):
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        self.env["MISE_ENV"] = "personal"
        mise = bin_dir / "mise"
        mise.write_text("""#!/bin/sh
set -eu
case "$*" in
  "-C $HOME install")
    test -f "$HOME/.config/mise/mise.$MISE_ENV.toml"
    touch "$HOME/installed" ;;
  "-C $HOME which herdr")
    test -f "$HOME/installed"
    echo "$HOME/herdr" ;;
  "bootstrap --only files") touch "$HOME/bootstrap" ;;
  *) exit 1 ;;
esac
""")
        mise.chmod(0o755)
        herdr = self.home / "herdr"
        herdr.write_text('#!/bin/sh\necho "$@" >> "$HOME/plugins"\n')
        herdr.chmod(0o755)

        self.install("setup")
        self.assertIn("git-main-status/ --enabled", (self.home / "plugins").read_text())
        self.assertEqual((self.home / "bootstrap").exists(), sys.platform == "darwin")

    def test_link_recognizes_previous_cursor_marker(self):
        rule = self.home / ".cursor/rules/general.mdc"
        rule.parent.mkdir(parents=True)
        rule.write_text("<!-- Managed by dotfiles: mise run install -->\n")
        self.install()
        self.assertIn("<!-- Managed by dotfiles -->", rule.read_text())

    def test_stow_conflict_leaves_skills_untouched(self):
        skills = self.home / ".agents/skills"
        skills.mkdir(parents=True)
        stale = skills / "retired-test-skill"
        stale.symlink_to(ROOT / "home/.agents/skills/retired-test-skill")
        (self.home / ".bashrc").write_text("unmanaged dotfile\n")

        result = self.install(check=False)

        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(stale.is_symlink())
        self.assertFalse((skills / "review").exists())

    def test_install_preserves_unmanaged_skills_and_prunes_owned_links(self):
        skills = self.home / ".agents/skills"
        local_skill = skills / "review/local.txt"
        local_skill.parent.mkdir(parents=True)
        local_skill.write_text("unmanaged skill\n")
        foreign = skills / "foreign"
        foreign.symlink_to(self.root / ROOT.name / "unrelated")
        stale = skills / "retired-test-skill"
        stale.symlink_to(ROOT / "home/.agents/skills/retired-test-skill")

        self.install()

        self.assertEqual(local_skill.read_text(), "unmanaged skill\n")
        self.assertTrue(foreign.is_symlink())
        self.assertFalse(stale.is_symlink())
        self.assertEqual((skills / "go-code").resolve(), ROOT / "home/.agents/skills/go-code")

    def test_workspace_focus_updates_only_clean_fast_forwards(self):
        upstream = self.root / "upstream"
        upstream.mkdir()
        self.git(upstream, "init", "-b", "main")
        self.git(upstream, "commit", "--allow-empty", "-m", "initial")
        checkout = self.root / "checkout"
        self.command("git", "clone", str(upstream), str(checkout))
        old_head = self.git(checkout, "rev-parse", "HEAD")
        (upstream / "upstream.txt").write_text("upstream work\n")
        self.git(upstream, "add", "upstream.txt")
        self.git(upstream, "commit", "-m", "upstream change")
        new_head = self.git(upstream, "rev-parse", "HEAD")
        workspace = {"workspace_id": "test", "worktree": {"checkout_path": str(checkout)}}
        herdr = self.root / "herdr"
        herdr.write_text(
            "#!/bin/sh\n"
            "case $2 in\n"
            f"  get) cat <<'JSON'\n{json.dumps({'result': {'workspace': workspace}})}\nJSON\n    ;;\n"
            f"  list) cat <<'JSON'\n{json.dumps({'result': {'workspaces': [workspace]}})}\nJSON\n    ;;\n"
            "  *) exit 1 ;;\nesac\n"
        )
        herdr.chmod(0o700)
        self.env.update(HERDR_BIN_PATH=str(herdr), HERDR_WORKSPACE_ID="test")

        self.command(sys.executable, REFRESH, "refresh-all")
        self.assertEqual(self.git(checkout, "rev-parse", "origin/main"), new_head)
        self.assertEqual(self.git(checkout, "rev-parse", "HEAD"), old_head)

        local_file = checkout / "local.txt"
        local_file.write_text("local work\n")
        for staged in (False, True):
            with self.subTest(staged=staged):
                if staged:
                    self.git(checkout, "add", "local.txt")
                self.command(sys.executable, REFRESH, "refresh-workspace")
                self.assertEqual(self.git(checkout, "rev-parse", "HEAD"), old_head)
                self.assertEqual(local_file.read_text(), "local work\n")
        self.git(checkout, "reset", "--", "local.txt")
        local_file.unlink()

        self.git(checkout, "commit", "--allow-empty", "-m", "local change")
        diverged_head = self.git(checkout, "rev-parse", "HEAD")
        self.command(sys.executable, REFRESH, "refresh-workspace")
        self.assertEqual(self.git(checkout, "rev-parse", "HEAD"), diverged_head)
        self.git(checkout, "reset", "--hard", old_head)

        self.git(checkout, "bisect", "start", "--no-checkout", new_head, old_head)
        self.command(sys.executable, REFRESH, "refresh-workspace")
        self.assertEqual(self.git(checkout, "rev-parse", "HEAD"), old_head)
        result = self.command(sys.executable, REFRESH, "update-workspace", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git(checkout, "rev-parse", "HEAD"), old_head)

        self.git(checkout, "bisect", "reset")
        self.git(checkout, "update-ref", "refs/remotes/origin/main", old_head)
        self.command(sys.executable, REFRESH, "refresh-workspace")
        self.assertEqual(self.git(checkout, "rev-parse", "HEAD"), new_head)
        self.assertEqual((checkout / "upstream.txt").read_text(), "upstream work\n")
