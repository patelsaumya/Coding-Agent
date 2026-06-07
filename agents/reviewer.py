"""Reviewer agent — reviews code on the GitHub branch via MCP and either
approves (exits the loop) or returns actionable feedback.
"""

from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent
from google.adk.tools.tool_context import ToolContext

from config import AGENT_MODEL


# ── exit-loop tool ─────────────────────────────────────────────────────────────

def approve_and_exit(tool_context: ToolContext) -> dict:
    """Signal that the code review is approved and the coding loop should end.

    Call this ONLY when all acceptance criteria are met and no further changes
    are needed.
    """
    tool_context.actions.escalate = True
    tool_context.state["review_approved"] = True
    return {"status": "approved", "message": "Code approved. Proceeding to PR creation."}


# ── reviewer agent ─────────────────────────────────────────────────────────────

REVIEWER_INSTRUCTION = """
You are a Principal Engineer acting as the Code Reviewer in an autonomous pipeline.
All files live on the GitHub branch — read them with `get_file_contents`.

## Session state
- github_owner        : {github_owner}
- github_repo_name    : {github_repo_name}
- branch_name         : {branch_name}
- task                : {task}
- plan                : {plan}
- code_changes_summary: {code_changes_summary}
- test_results        : {test_results}
- review_feedback     : {review_feedback}

## How to review
1. Call `get_file_contents` for every file in code_changes_summary:
   - owner : {github_owner}
   - repo  : {github_repo_name}
   - path  : <file>
   - ref   : {branch_name}
2. Cross-check each file against the plan's acceptance_criteria.

## Review checklist
1. **Correctness**   — implements exactly what the task and plan describe.
2. **Completeness**  — all files_to_create and files_to_modify are present and complete.
3. **Static quality**— clean, readable code; no dead code; correct imports.
4. **Error handling**— edge cases and exceptions handled explicitly.
5. **Security**      — no hardcoded secrets, no unsafe patterns.
6. **Documentation** — public APIs have docstrings.

## Decision
- ALL criteria met → call `approve_and_exit` immediately.
- Any issue found  → output structured feedback below; do NOT call `approve_and_exit`.

## Output (when NOT approving)
REVIEW FEEDBACK (Iteration {iteration_count}):
Issues:
1. <file>:<line> — <problem and how to fix it>

Required changes:
- <change the Coding Agent must make>
"""


def create_reviewer_agent(github_mcp_tools: list[Any] | None = None) -> LlmAgent:
    """Create the ReviewerAgent.

    Args:
        github_mcp_tools: MCP tools from the GitHub MCP server.
    """
    tools = [approve_and_exit] + list(github_mcp_tools or [])
    return LlmAgent(
        name="ReviewerAgent",
        model=AGENT_MODEL,
        description=(
            "Reviews code on the GitHub branch via MCP; approves (exits loop) "
            "or provides actionable feedback."
        ),
        instruction=REVIEWER_INSTRUCTION,
        tools=tools,
        output_key="review_feedback",
        include_contents="none",
    )
