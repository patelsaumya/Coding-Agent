"""Git operation tools that wrap the git CLI via subprocess."""

from __future__ import annotations

import subprocess
from typing import Any, Dict, List

from google.adk.tools.tool_context import ToolContext


def _run_git(args: List[str], repo_path: str) -> Dict[str, Any]:
    """Run a git command inside repo_path and return stdout/stderr."""
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=repo_path,
            capture_output=True,
            text=True,
            check=False,
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
            "returncode": result.returncode,
        }
    except FileNotFoundError:
        return {"success": False, "error": "git executable not found on PATH"}
    except Exception as exc:  # pylint: disable=broad-except
        return {"success": False, "error": str(exc)}


def _ref_exists(repo_path: str, ref: str) -> bool:
    r = _run_git(["rev-parse", "--verify", ref], repo_path)
    return bool(r["success"])


def _ensure_base_branch(repo_path: str, requested: str) -> tuple[bool, str, str]:
    """Check out a usable base branch.

    Tries: requested name, then main, master, develop (local or origin/*),
    then ``origin/HEAD``. Updates are best-effort when local branch is missing
    but ``origin/<name>`` exists.
    """
    requested = (requested or "main").strip()

    _run_git(["fetch", "origin"], repo_path)

    candidates: List[str] = []
    for name in (requested, "main", "master", "develop"):
        if name and name not in candidates:
            candidates.append(name)

    for name in candidates:
        if _ref_exists(repo_path, f"refs/heads/{name}"):
            r = _run_git(["checkout", name], repo_path)
            if r["success"]:
                return True, name, ""
            continue
        if _ref_exists(repo_path, f"refs/remotes/origin/{name}"):
            r = _run_git(["checkout", "-B", name, f"origin/{name}"], repo_path)
            if r["success"]:
                return True, name, ""

    sym = _run_git(["symbolic-ref", "-q", "refs/remotes/origin/HEAD"], repo_path)
    if sym["success"] and sym["stdout"]:
        ref = sym["stdout"].strip()
        prefix = "refs/remotes/origin/"
        if ref.startswith(prefix):
            name = ref[len(prefix) :]
            r = _run_git(["checkout", "-B", name, ref], repo_path)
            if r["success"]:
                return True, name, ""

    hint = (
        f"No local or origin branch matched {requested!r}. "
        "Run: git fetch origin && git branch -a. "
        "Or pass --base-branch with your default branch (often main or master)."
    )
    return False, requested, hint


def create_branch(branch_name: str, tool_context: ToolContext) -> Dict[str, Any]:
    """Create and checkout a new git branch from the current HEAD.

    Args:
        branch_name: Name of the new branch (e.g. 'feature/add-login').
        tool_context: Injected by the ADK framework.

    Returns:
        Dict with 'success', 'branch_name', 'stdout', and 'stderr'.
    """
    repo_path: str = tool_context.state.get("repo_path", ".")
    base_branch: str = tool_context.state.get("base_branch", "main")

    ok, effective_base, err_hint = _ensure_base_branch(repo_path, base_branch)
    if not ok:
        return {
            "success": False,
            "step": "checkout_base",
            "stderr": err_hint,
            "stdout": "",
            "returncode": 1,
            "branch_name": branch_name,
        }

    if effective_base != base_branch:
        tool_context.state["base_branch"] = effective_base

    _run_git(["pull", "--ff-only"], repo_path)

    result = _run_git(["checkout", "-b", branch_name], repo_path)
    if result["success"]:
        tool_context.state["branch_name"] = branch_name

    out: Dict[str, Any] = {**result, "branch_name": branch_name}
    out["resolved_base_branch"] = effective_base
    return out


def get_current_branch(tool_context: ToolContext) -> Dict[str, Any]:
    """Return the name of the currently checked-out git branch.

    Args:
        tool_context: Injected by the ADK framework.

    Returns:
        Dict with 'success' and 'branch' keys.
    """
    repo_path: str = tool_context.state.get("repo_path", ".")

    result = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], repo_path)
    if result["success"]:
        return {**result, "branch": result["stdout"]}

    return result


def get_git_status(tool_context: ToolContext) -> Dict[str, Any]:
    """Return the short git status of the working tree.

    Args:
        tool_context: Injected by the ADK framework.

    Returns:
        Dict with 'success' and 'status' (porcelain output) keys.
    """
    repo_path: str = tool_context.state.get("repo_path", ".")

    result = _run_git(["status", "--short"], repo_path)
    if result["success"]:
        return {**result, "status": result["stdout"]}

    return result


def get_git_diff(tool_context: ToolContext) -> Dict[str, Any]:
    """Return the unified diff of all unstaged and staged changes.

    Args:
        tool_context: Injected by the ADK framework.

    Returns:
        Dict with 'success' and 'diff' keys.
    """
    repo_path: str = tool_context.state.get("repo_path", ".")

    staged = _run_git(["diff", "--cached"], repo_path)
    unstaged = _run_git(["diff"], repo_path)

    diff = f"{staged.get('stdout', '')}\n{unstaged.get('stdout', '')}".strip()
    return {"success": True, "diff": diff}


def stage_files(file_paths: List[str], tool_context: ToolContext) -> Dict[str, Any]:
    """Stage specific files (or '.' for all changes) for the next commit.

    Args:
        file_paths: List of file paths to stage relative to the repo root.
            Pass ['.'] to stage all changes.
        tool_context: Injected by the ADK framework.

    Returns:
        Dict with 'success', 'staged_files', 'stdout', and 'stderr'.
    """
    repo_path: str = tool_context.state.get("repo_path", ".")

    result = _run_git(["add", *file_paths], repo_path)
    return {**result, "staged_files": file_paths}


def commit_changes(commit_message: str, tool_context: ToolContext) -> Dict[str, Any]:
    """Commit staged changes with a descriptive message.

    Args:
        commit_message: The commit message (subject line + optional body).
        tool_context: Injected by the ADK framework.

    Returns:
        Dict with 'success', 'commit_hash', 'stdout', and 'stderr'.
    """
    repo_path: str = tool_context.state.get("repo_path", ".")

    result = _run_git(["commit", "-m", commit_message], repo_path)
    if result["success"]:
        hash_result = _run_git(["rev-parse", "--short", "HEAD"], repo_path)
        return {**result, "commit_hash": hash_result.get("stdout", "")}

    return result


def push_branch(tool_context: ToolContext) -> Dict[str, Any]:
    """Push the current branch to the 'origin' remote, setting the upstream.

    Args:
        tool_context: Injected by the ADK framework.

    Returns:
        Dict with 'success', 'branch_name', 'stdout', and 'stderr'.
    """
    repo_path: str = tool_context.state.get("repo_path", ".")
    branch_name: str = tool_context.state.get("branch_name", "")

    if not branch_name:
        cur = get_current_branch(tool_context)
        branch_name = cur.get("branch", "")

    result = _run_git(
        ["push", "--set-upstream", "origin", branch_name],
        repo_path,
    )
    return {**result, "branch_name": branch_name}