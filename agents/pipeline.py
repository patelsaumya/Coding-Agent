"""Assembles the full autonomous coding pipeline (remote-only / GitHub MCP mode).

Architecture
============

SequentialAgent  "AutonomousCodingPipeline"
├── PlannerAgent        — analyse task → structured JSON plan
├── GitBranchAgent      — create feature branch via GitHub MCP `create_branch`
├── LoopAgent  "CodingReviewLoop"  (max_iterations configurable)
│   ├── CodingAgent     — read files (`get_file_contents`) + commit (`push_files`) via MCP
│   ├── ExecutorAgent   — static analysis via `get_file_contents` + LLM reasoning
│   ├── ReviewerAgent   — review files via `get_file_contents`; calls approve_and_exit()
│   └── LoopCheckerAgent— increments counter; escalates when review approved
└── PRCreationAgent     — raise pull request via GitHub MCP `create_pull_request`

All GitHub operations go through the GitHub MCP server — NO local git clone needed.
github_mcp_tools (from MCPToolset.from_server) are distributed to every agent.
"""

from __future__ import annotations

from typing import Any

from google.adk.agents import LoopAgent, SequentialAgent

import config
from agents.planner import create_planner_agent
from agents.coder import create_coder_agent
from agents.executor import create_executor_agent
from agents.reviewer import create_reviewer_agent
from agents.git_agent import create_branch_agent
from agents.pr_agent import create_pr_agent
from agents.loop_checker import LoopCheckerAgent


def build_pipeline(github_mcp_tools: list[Any] | None = None) -> SequentialAgent:
    """Build and return the root SequentialAgent pipeline.

    Args:
        github_mcp_tools: MCP tool objects from MCPToolset.from_server().
                          These are forwarded to every agent so they can all
                          call the GitHub API.

    Returns:
        A SequentialAgent ready to be handed to an ADK Runner.
    """
    mcp = list(github_mcp_tools or [])

    coding_loop = LoopAgent(
        name="CodingReviewLoop",
        description=(
            "Iteratively codes, analyses, and reviews until the Reviewer approves "
            "or the maximum number of iterations is reached."
        ),
        sub_agents=[
            create_coder_agent(github_mcp_tools=mcp),
            create_executor_agent(github_mcp_tools=mcp),
            create_reviewer_agent(github_mcp_tools=mcp),
            LoopCheckerAgent(
                name="LoopCheckerAgent",
                description="Tracks iterations and escalates when the review is approved.",
            ),
        ],
        max_iterations=config.MAX_CODING_ITERATIONS,
    )

    return SequentialAgent(
        name="AutonomousCodingPipeline",
        description=(
            "End-to-end autonomous coding agent: plans, branches, codes, reviews, "
            "and raises a pull request — all via the GitHub MCP API."
        ),
        sub_agents=[
            create_planner_agent(),
            create_branch_agent(github_mcp_tools=mcp),
            coding_loop,
            create_pr_agent(extra_tools=mcp),
        ],
    )
