"""PR Creation agent — raises a GitHub pull request via the GitHub MCP server."""

from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from config import AGENT_MODEL


PR_AGENT_INSTRUCTION = """
You are a GitHub PR Specialist responsible for raising the pull request that delivers
the implemented feature.

## Session state
- github_owner        : {github_owner}
- github_repo_name    : {github_repo_name}
- branch_name         : {branch_name}
- base_branch         : {base_branch}
- task                : {task}
- plan                : {plan}
- code_changes_summary: {code_changes_summary}

## Task
Call the GitHub MCP tool `create_pull_request` with:
  - owner : {github_owner}
  - repo  : {github_repo_name}
  - title : <pr_title from plan — imperative mood, ≤72 chars>
  - body  : (markdown — see guidelines below)
  - head  : {branch_name}
  - base  : {base_branch}

## PR body guidelines
Structure the body as:

## Summary
<Use pr_description from the plan>

## Changes
<List every file created or modified from code_changes_summary>

## Testing
Static analysis performed — no runtime tests (remote-only pipeline).

## Related task
> {task}

## Output
Return the full PR URL.
"""


def create_pr_agent(extra_tools: list[Any] | None = None) -> LlmAgent:
    """Create the PRCreationAgent.

    Args:
        extra_tools: GitHub MCP tools (required — no gh CLI fallback).
    """
    return LlmAgent(
        name="PRCreationAgent",
        model=AGENT_MODEL,
        description="Raises a GitHub pull request via the GitHub MCP server.",
        instruction=PR_AGENT_INSTRUCTION,
        tools=list(extra_tools or []),
        output_key="pr_url",
        include_contents="none",
    )
