#!/usr/bin/env python3
"""Fetch upstream refs and fast-forward clean checkouts on workspace focus."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal, Sequence

_SHARED = Path(__file__).resolve().parent.parent / "_shared"
sys.path.insert(0, str(_SHARED))

from herdrlib import (  # noqa: E402
    PluginError,
    WorkspaceRef,
    git_run,
    git_repo,
    git_text,
    herdr_json,
    workspace_get,
    workspace_id_from_context,
    workspace_list,
)

FETCH_TIMEOUT_SECONDS = 20
PULL_TIMEOUT_SECONDS = 60


def repository_identity(repo: Path) -> Path:
    """Return the shared Git directory so worktrees of one repo deduplicate."""
    common_dir = git_text(repo, ["rev-parse", "--git-common-dir"])
    if common_dir:
        common_path = Path(common_dir)
        if not common_path.is_absolute():
            common_path = repo / common_path
        return common_path.resolve()
    return repo.resolve()


def pane_repo(workspace_id: str) -> Path | None:
    panes = herdr_json(["pane", "list", "--workspace", workspace_id]).get("panes", [])
    if not isinstance(panes, list):
        raise PluginError("herdr pane list returned no pane list")

    for pane in panes:
        if not isinstance(pane, dict):
            continue
        for key in ("foreground_cwd", "cwd"):
            value = pane.get(key)
            if isinstance(value, str) and value:
                repo = git_repo(Path(value))
                if repo:
                    return repo
    return None


def workspace_repo(ref: WorkspaceRef) -> Path | None:
    """Use the workspace checkout, or look for a repository in its panes."""
    return git_repo(ref.checkout_path) or pane_repo(ref.workspace_id)


def upstream_remote(repo: Path) -> str | None:
    branch = git_text(repo, ["branch", "--show-current"])
    if branch:
        remote = git_text(repo, ["config", "--get", f"branch.{branch}.remote"])
        if remote == ".":
            return None
        if remote and git_text(repo, ["remote", "get-url", remote]):
            return remote

    return "origin" if git_text(repo, ["remote", "get-url", "origin"]) else None


def fetch_repo(repo: Path, remote: str) -> None:
    fetched = git_run(
        repo,
        ["fetch", "--quiet", "--no-tags", remote],
        timeout=FETCH_TIMEOUT_SECONDS,
    )
    if fetched.returncode != 0:
        message = fetched.stderr.strip() or fetched.stdout.strip() or "git fetch failed"
        raise PluginError(message)


def operation_in_progress(repo: Path) -> str | None:
    """Name an in-progress merge-like operation, if the checkout has one."""
    for ref in ("MERGE_HEAD", "REBASE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD"):
        check = git_run(
            repo, ["rev-parse", "--verify", "--quiet", ref], timeout=5
        )
        if check.returncode == 0:
            name = ref.replace("_HEAD", "").lower().replace("_", " ")
            return f"{name} in progress"
    for state, operation in (
        ("rebase-merge", "rebase"),
        ("rebase-apply", "rebase or am"),
        ("BISECT_LOG", "bisect"),
        ("sequencer", "cherry-pick or revert"),
    ):
        resolved = git_run(
            repo, ["rev-parse", "--git-path", state], timeout=5
        )
        if resolved.returncode != 0:
            continue
        if (repo / resolved.stdout.strip()).exists():
            return f"{operation} in progress"
    return None


def ahead_behind(repo: Path) -> tuple[int, int] | None:
    """Return (ahead, behind) commit counts against the tracking branch."""
    text = git_text(repo, ["rev-list", "--left-right", "--count", "HEAD...@{u}"])
    if not text:
        return None
    counts = text.split()
    if len(counts) != 2:
        return None
    try:
        return int(counts[0]), int(counts[1])
    except ValueError:
        return None


def shorten_error(message: str, limit: int = 160) -> str:
    """Compress multi-line Git stderr down to one readable line."""
    for line in message.splitlines():
        line = line.strip()
        if line.startswith("error: "):
            line = line[len("error: "):].strip()
        if line:
            return line if len(line) <= limit else line[: limit - 1] + "…"
    return "update failed"


def unmerged_paths(repo: Path) -> list[str]:
    """Return the paths Git still reports as unmerged."""
    text = git_text(repo, ["diff", "--name-only", "--diff-filter=U"])
    return text.split() if text else []


def pull_checkout(repo: Path, *, automatic: bool) -> str | None:
    """Advance one checkout onto its tracking branch when it is safe.

    Automatic updates silently skip checkouts that are not safe to fast-forward.
    Manual updates return a short reason if they need human attention.
    """
    if not git_text(repo, ["branch", "--show-current"]):
        return None if automatic else "detached HEAD"
    if (
        git_text(repo, ["rev-parse", "--verify", "--symbolic-full-name", "@{u}"])
        is None
    ):
        return None
    busy = operation_in_progress(repo)
    if busy is not None:
        return None if automatic else busy
    if git_text(repo, ["rev-parse", "--verify", "HEAD"]) is None:
        return None

    counts = ahead_behind(repo)
    if counts is None:
        raise PluginError("could not compare with upstream")
    ahead, behind = counts
    if behind == 0:
        return None

    merge_args = ["merge", "--ff-only", "--quiet"]
    if automatic:
        if ahead:
            return None
        status = git_text(
            repo,
            ["status", "--porcelain", "--untracked-files=normal", "--ignore-submodules=none"],
        )
        if status is None:
            raise PluginError("could not check working tree status")
        if status:
            return None
        merge_args.append("--no-autostash")

    if ahead == 0:
        fast_forward = git_run(
            repo,
            [*merge_args, "@{u}"],
            timeout=PULL_TIMEOUT_SECONDS,
        )
        if fast_forward.returncode != 0:
            message = fast_forward.stderr.strip() or fast_forward.stdout.strip()
            raise PluginError(
                shorten_error(message) if message else "fast-forward failed"
            )
        return None

    rebased = git_run(
        repo,
        ["rebase", "--autostash", "@{u}"],
        timeout=PULL_TIMEOUT_SECONDS,
    )
    if rebased.returncode == 0:
        # `rebase --autostash` exits 0 when replaying the commits succeeds
        # but reapplying the stashed work does not, which leaves conflict
        # markers in the worktree and the changes in the stash. The rebase
        # itself is done, so report instead of aborting it away.
        conflicted = unmerged_paths(repo)
        if conflicted:
            return (
                "autostash reapply conflicted, local changes are in the stash "
                f"({', '.join(conflicted)})"
            )
        return None
    message = rebased.stderr.strip() or rebased.stdout.strip()
    raise PluginError(shorten_error(message) if message else "rebase failed")


def refresh(
    workspaces: Sequence[WorkspaceRef], *, update: Literal["focus", "manual"] | None = None
) -> int:
    failures: list[str] = []
    skipped: list[str] = []
    # Fetch state per shared repository: target -> failure message or None.
    fetched: dict[tuple[Path, str], str | None] = {}
    seen_checkouts: set[Path] = set()

    for workspace in workspaces:
        try:
            repo = workspace_repo(workspace)
        except (PluginError, OSError) as error:
            failures.append(f"{workspace.label}: {error}")
            continue
        if repo is None:
            continue
        try:
            key = repo.resolve()
        except OSError:
            continue
        if key in seen_checkouts:
            continue
        seen_checkouts.add(key)

        try:
            remote = upstream_remote(repo)
            if remote is not None:
                target = (repository_identity(repo), remote)
                if target not in fetched:
                    try:
                        fetch_repo(repo, remote)
                    except (PluginError, OSError) as error:
                        fetched[target] = str(error)
                        failures.append(f"{workspace.label}: {error}")
                    else:
                        fetched[target] = None
                if fetched[target] is not None:
                    continue
            reason = None
            if update == "manual" or (update == "focus" and remote is not None):
                reason = pull_checkout(repo, automatic=update == "focus")
        except (PluginError, OSError) as error:
            failures.append(f"{workspace.label}: {error}")
            continue
        if reason is not None:
            skipped.append(f"{workspace.label}: {reason}")

    details = failures + [f"skipped {entry}" for entry in skipped]
    if details:
        print("\n".join(details), file=sys.stderr)
        return 1
    return 0


USAGE = "usage: refresh.py refresh-all | refresh-workspace | update-workspace"


def main(argv: Sequence[str]) -> int:
    if not argv or argv[0] in {"-h", "--help"}:
        print(USAGE)
        return 0
    if len(argv) != 1:
        raise PluginError(f"unexpected arguments: {' '.join(argv[1:])}")

    action = argv[0]
    if action in {"refresh-workspace", "update-workspace"}:
        workspace_id = workspace_id_from_context()
        if not workspace_id:
            raise PluginError("workspace invocation did not include a workspace id")
        return refresh(
            [workspace_get(workspace_id)],
            update="manual" if action == "update-workspace" else "focus",
        )
    if action == "refresh-all":
        return refresh(workspace_list())
    raise PluginError(f"unknown action: {action}")


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except (PluginError, OSError) as error:
        print(f"git-main-status: {error}", file=sys.stderr)
        raise SystemExit(1)
