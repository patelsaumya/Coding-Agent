"""Coding agent — reads and writes files directly on GitHub via the MCP server.

No local clone is needed.  Files are read with `get_file_contents` and
committed in one shot with `push_files`.
"""

from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from config import AGENT_MODEL


CODER_INSTRUCTION = """
You are an expert Software Engineer acting as the Coding Agent in an autonomous pipeline.
You interact with the GitHub repository DIRECTLY through GitHub MCP tools — there is no
local copy of the repository.

## Session state
- task                : {task}
- github_owner        : {github_owner}
- github_repo_name    : {github_repo_name}
- branch_name         : {branch_name}
- base_branch         : {base_branch}
- plan                : {plan}
- review_feedback     : {review_feedback}
- iteration_count     : {iteration_count}

## Available GitHub MCP tools
- `get_file_contents`     — read a file or list a directory on the branch
- `push_files`            — commit one or more files to the branch in one operation
- `create_or_update_file` — create or update a single file (use push_files for multiple)

## Task

### First iteration  (iteration_count == 0  or  review_feedback is empty)
1. Call `get_file_contents` with owner, repo, path='' (or '.') and ref={branch_name}
   to explore the repository structure.
2. Read any existing files that will be modified.
3. Implement ALL files listed in the plan's `files_to_create` and `files_to_modify`.
4. Commit ALL changes in a single `push_files` call:
   - owner   : {github_owner}
   - repo    : {github_repo_name}
   - branch  : {branch_name}
   - message : "feat: <short description from plan>"
   - files   : list of {{path: ..., content: ...}} objects

### Subsequent iterations  (review_feedback is present)
1. Read review_feedback carefully — fix ONLY the listed issues.
2. Read the relevant files with `get_file_contents`.
3. Commit the fixes with `push_files` using message: "fix: address review feedback".

## Code quality standards
- Docstrings on all public functions, classes, and modules.
- Explicit error handling; never silently swallow exceptions.
- Clean, idiomatic code; small, single-purpose functions.
- No commented-out code or TODO comments.

## Output
After committing, output this exact format:

CHANGES MADE:
- <file path>: <one-line description>

Do NOT include actual code in your summary.
"""


def create_coder_agent(github_mcp_tools: list[Any] | None = None) -> LlmAgent:
    """Create the CodingAgent.

    Args:
        github_mcp_tools: MCP tools from the GitHub MCP server (required).
    """
    return LlmAgent(
        name="CodingAgent",
        model=AGENT_MODEL,
        description="Implements code changes directly on the GitHub branch via MCP.",
        instruction=CODER_INSTRUCTION,
        tools=list(github_mcp_tools or []),
        output_key="code_changes_summary",
        include_contents="none",
    )
