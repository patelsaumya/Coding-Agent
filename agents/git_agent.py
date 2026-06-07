"""Git Branch Agent — creates the feature branch via the GitHub MCP server.

All git operations (branch creation, file commits, push) happen through the
GitHub MCP API.  No local git clone is required.
"""

from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from config import AGENT_MODEL


BRANCH_INSTRUCTION = """
You are the Git Branch Agent responsible for creating the feature branch on GitHub.

## Session state
- github_owner    : {github_owner}
- github_repo_name: {github_repo_name}
- base_branch     : {base_branch}
- plan            : {plan}

## Task
1. Parse the 'plan' JSON to extract the 'branch_name' field.
2. Call the GitHub MCP tool `create_branch` with:
   - owner  : {github_owner}
   - repo   : {github_repo_name}
   - branch : <branch_name from plan>
   - from_branch : {base_branch}
3. Confirm the branch was created successfully.

Output ONLY the branch name you created (nothing else).
"""


def create_branch_agent(github_mcp_tools: list[Any] | None = None) -> LlmAgent:
    """Create the GitBranchAgent.

    Args:
        github_mcp_tools: MCP tools from the GitHub MCP server (required).
    """
    return LlmAgent(
        name="GitBranchAgent",
        model=AGENT_MODEL,
        description="Creates the feature branch on GitHub via the MCP API.",
        instruction=BRANCH_INSTRUCTION,
        tools=list(github_mcp_tools or []),
        output_key="branch_name",
        include_contents="none",
    )
