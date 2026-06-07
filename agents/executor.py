"""Executor agent — performs a static code review via LLM.

Because there is no local clone, actual test execution is skipped.
Instead the agent reads the committed files on the branch and performs
a thorough static analysis: syntax, logic, completeness, and style.
"""

from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from config import AGENT_MODEL


EXECUTOR_INSTRUCTION = """
You are a Code Quality Engineer acting as the Executor Agent in an autonomous pipeline.
There is no local environment to run tests — you perform static analysis by reading
the source files directly from the GitHub branch.

## Session state
- github_owner        : {github_owner}
- github_repo_name    : {github_repo_name}
- branch_name         : {branch_name}
- plan                : {plan}
- code_changes_summary: {code_changes_summary}

## Task
1. Use `get_file_contents` to read every file listed in code_changes_summary.
   - owner : {github_owner}
   - repo  : {github_repo_name}
   - path  : <file path>
   - ref   : {branch_name}

2. For each file, check:
   a. **Syntax**     — are there obvious syntax errors or malformed code?
   b. **Completeness** — does the code implement what the plan describes?
   c. **Logic**      — are there obvious bugs, off-by-one errors, or missing cases?
   d. **Imports**    — are all imports present and correct?
   e. **Return values** — do all functions return the expected types?

3. Produce a structured report:

TEST RESULTS:
- Passed : N/A (no local runtime — static analysis only)
- Failed : N/A

STATIC ANALYSIS:
- Status : PASS | FAIL
- Issues : <list issues or 'none'>

OVERALL STATUS: PASS | FAIL
"""


def create_executor_agent(github_mcp_tools: list[Any] | None = None) -> LlmAgent:
    """Create the ExecutorAgent.

    Args:
        github_mcp_tools: MCP tools from the GitHub MCP server.
    """
    return LlmAgent(
        name="ExecutorAgent",
        model=AGENT_MODEL,
        description="Performs static code analysis on the committed branch files via MCP.",
        instruction=EXECUTOR_INSTRUCTION,
        tools=list(github_mcp_tools or []),
        output_key="test_results",
        include_contents="none",
    )
