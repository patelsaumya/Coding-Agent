# Manual Tools Mode (Local-Clone)

The `tools/` package provides pure-Python ADK tools that replace the GitHub MCP server when you have a **local clone** of the repository.

---

## When to use

| | GitHub MCP mode | Manual tools mode |
|---|---|---|
| Local clone required | No | **Yes** |
| Real test execution | No (static analysis only) | Yes (`run_command` / `run_tests`) |
| Works offline | No | Yes |
| GitHub API rate limits | Yes | No |

---

## Available tools

### `tools/file_tools.py`

All paths are resolved relative to `repo_path` in the session state.

| Tool | Description |
|------|-------------|
| `read_file(file_path)` | Read a file's full contents |
| `write_file(file_path, content)` | Write or overwrite a file; creates parent directories |
| `list_directory(directory_path)` | Non-recursive listing with file/dir type annotation |
| `create_directory(directory_path)` | Create a directory and any missing parents |
| `delete_file(file_path)` | Delete a file |

### `tools/git_tools.py`

Wrappers around the `git` CLI via `subprocess`.  Working directory comes from `repo_path` in session state.

| Tool | Description |
|------|-------------|
| `create_branch(branch_name)` | Fetch origin, check out base branch, create and check out new branch |
| `get_current_branch()` | Return the current branch name |
| `get_git_status()` | Return `git status --short` output |
| `get_git_diff()` | Return unified diff of staged + unstaged changes |
| `stage_files(file_paths)` | Stage specific files (pass `['.']` for all) |
| `commit_changes(commit_message)` | Commit staged changes; returns short commit hash |
| `push_branch()` | Push the current branch to `origin` with upstream tracking |

> **Branch resolution** — `create_branch` tries the requested base branch first, then falls back through `main`, `master`, and `develop` (local or remote), so it works regardless of the default branch name.

### `tools/execution_tools.py`

| Tool | Description |
|------|-------------|
| `run_command(command, timeout_seconds=60)` | Run any shell command inside `repo_path`; returns stdout, stderr, returncode |
| `run_tests(test_path, extra_args="")` | Run pytest against `test_path` inside `repo_path` |

> **`run_tests` is currently stubbed** — it always returns a passing result.  To enable real test execution, uncomment the implementation block at the bottom of [tools/execution_tools.py](../tools/execution_tools.py#L76).

---

## MCP tool ↔ manual tool equivalence

| GitHub MCP tool | Manual tool equivalent |
|-----------------|------------------------|
| `get_file_contents` | `read_file` |
| `push_files` / `create_or_update_file` | `write_file` → `stage_files` → `commit_changes` → `push_branch` |
| `create_branch` | `create_branch` (git_tools) |
| `create_pull_request` | No equivalent — use [PyGithub](https://pygithub.readthedocs.io) (already in `requirements.txt`) or `gh pr create` |

---

## How to wire manual tools into the pipeline

Switching to manual tools requires **three changes**: updating the agent prompts, building the pipeline with the manual tool list, and setting `repo_path` in the initial session state.

### Step 1 — clone the target repository

```bash
git clone https://github.com/owner/repo /path/to/local/clone
```

### Step 2 — update the agent instruction prompts

The agent instructions in `agents/` are written for GitHub MCP tool names.  Update each prompt to use the manual equivalents:

| Agent | File | Changes needed in the instruction string |
|-------|------|------------------------------------------|
| `CodingAgent` | [agents/coder.py](../agents/coder.py) | `get_file_contents` → `read_file`; `push_files`/`create_or_update_file` → `write_file` + `stage_files` + `commit_changes` + `push_branch` |
| `ExecutorAgent` | [agents/executor.py](../agents/executor.py) | `get_file_contents` → `read_file`; add `run_tests` / `run_command` for actual execution |
| `ReviewerAgent` | [agents/reviewer.py](../agents/reviewer.py) | `get_file_contents` → `read_file` |
| `GitBranchAgent` | [agents/git_agent.py](../agents/git_agent.py) | `create_branch` (MCP) → `create_branch` (git_tools) — same name, local implementation |
| `PRCreationAgent` | [agents/pr_agent.py](../agents/pr_agent.py) | `create_pull_request` has no direct equivalent — instruct the agent to call PyGithub or `gh pr create` via `run_command` |

### Step 3 — build and run the pipeline

```python
import asyncio
from agents.pipeline import build_pipeline
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
import config
from tools import (
    read_file, write_file, list_directory,
    create_branch, stage_files, commit_changes, push_branch,
    run_command, run_tests,
)

manual_tools = [
    read_file, write_file, list_directory,
    create_branch, stage_files, commit_changes, push_branch,
    run_command, run_tests,
]

initial_state = {
    "task": "Add input validation to the utils module",
    "repo_path": "/path/to/local/clone",   # required — all tools resolve paths here
    "github_repo": "owner/repo",
    "github_owner": "owner",
    "github_repo_name": "repo",
    "base_branch": "main",
    "plan": "",
    "branch_name": "",
    "code_changes_summary": "",
    "review_feedback": "",
    "test_results": "",
    "commit_info": "",
    "pr_url": "",
    "review_approved": False,
    "iteration_count": 0,
}

pipeline = build_pipeline(github_mcp_tools=manual_tools)

session_service = InMemorySessionService()
runner = Runner(agent=pipeline, app_name=config.APP_NAME, session_service=session_service)

session = await session_service.create_session(
    app_name=config.APP_NAME, user_id="agent_user", state=initial_state
)

async for event in runner.run_async(
    user_id="agent_user",
    session_id=session.id,
    new_message=types.Content(role="user", parts=[types.Part.from_text(text=initial_state["task"])]),
):
    pass  # handle events as needed
```

---

## CLI — adding local-repo support to `main.py`

The current `main.py` CLI only supports MCP mode.  To add a `--local-repo` flag, extend `_cli()` in [main.py](../main.py):

```python
parser.add_argument(
    "--local-repo",
    default=None,
    metavar="PATH",
    help="Path to a local clone. When set, manual tools are used instead of the GitHub MCP server.",
)
```

Then branch on the flag in the function body to build the pipeline with manual tools and skip the `_require_github_mcp()` context manager.

Once added, usage would be:

```bash
# MCP mode (current default — no local clone needed)
python main.py "Add type hints to utils.py" https://github.com/owner/repo

# Local-clone mode (after adding --local-repo)
python main.py "Add type hints to utils.py" owner/repo \
  --local-repo /path/to/local/clone \
  --base-branch main
```
