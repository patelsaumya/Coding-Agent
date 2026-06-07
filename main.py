"""Autonomous Coding Agent — entry point.

Public API
----------
    run_autonomous_coding_agent(task, github_url, base_branch)

Pass any GitHub repo URL — no local clone needed.  All file reads, branch
creation, commits, and PR creation happen through the GitHub MCP server.

Two MCP modes are supported (controlled by ``USE_REMOTE_MCP`` in .env):

* **Remote** (default, ``USE_REMOTE_MCP=true``): connects to GitHub's hosted
  MCP endpoint at ``https://api.githubcopilot.com/mcp/`` using your
  ``GITHUB_TOKEN`` as a Bearer token.  No binary installation required.

* **Local** (``USE_REMOTE_MCP=false``): spawns the ``github-mcp-server``
  binary via stdio.  Set ``GITHUB_MCP_SERVER_PATH`` if the binary is not on
  PATH.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import shutil
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import (
    StreamableHTTPConnectionParams,
    StdioConnectionParams,
)
from mcp import StdioServerParameters
from google.genai import types

import config
from agents.pipeline import build_pipeline
from logger import configure_logging, log_event, log_pipeline_end, log_pipeline_start

configure_logging("INFO")
log = logging.getLogger("agent.main")


# ── helpers ───────────────────────────────────────────────────────────────────

def _parse_github_url(github_url: str) -> tuple[str, str]:
    """Extract (owner, repo) from a GitHub URL or an 'owner/repo' slug.

    Accepted formats:
        https://github.com/owner/repo
        https://github.com/owner/repo.git
        git@github.com:owner/repo.git
        owner/repo
    """
    github_url = github_url.strip().rstrip("/")

    # HTTPS  e.g.  https://github.com/owner/repo[.git]
    m = re.match(r"https?://github\.com/([^/]+)/([^/]+?)(?:\.git)?$", github_url)
    if m:
        return m.group(1), m.group(2)

    # SSH  e.g.  git@github.com:owner/repo[.git]
    m = re.match(r"git@github\.com:([^/]+)/([^/]+?)(?:\.git)?$", github_url)
    if m:
        return m.group(1), m.group(2)

    # Plain slug  e.g.  owner/repo
    m = re.match(r"^([^/]+)/([^/]+)$", github_url)
    if m:
        return m.group(1), m.group(2)

    raise ValueError(
        f"Cannot parse GitHub URL/slug: {github_url!r}\n"
        "Expected formats:\n"
        "  https://github.com/owner/repo\n"
        "  git@github.com:owner/repo.git\n"
        "  owner/repo"
    )


# ── GitHub MCP context manager ────────────────────────────────────────────────

@asynccontextmanager
async def _require_github_mcp() -> AsyncIterator[list[Any]]:
    """Connect to the GitHub MCP server and yield its tools.

    Selects the transport based on ``config.USE_REMOTE_MCP``:

    * ``True``  → Streamable-HTTP connection to GitHub's hosted endpoint
                  (``https://api.githubcopilot.com/mcp/``).  No binary needed.
    * ``False`` → Stdio connection to a locally-installed ``github-mcp-server``
                  binary.
    """
    if config.USE_REMOTE_MCP:
        if not config.GITHUB_TOKEN:
            raise RuntimeError(
                "GITHUB_TOKEN is required for the remote GitHub MCP server.\n"
                "Set it in your .env file."
            )
        log.info(
            "Connecting to remote GitHub MCP server at %s",
            config.GITHUB_MCP_REMOTE_URL,
        )
        connection_params: Any = StreamableHTTPConnectionParams(
            url=config.GITHUB_MCP_REMOTE_URL,
            headers={"Authorization": f"Bearer {config.GITHUB_TOKEN}"},
            timeout=30.0,
            sse_read_timeout=300.0,
        )
    else:
        mcp_binary = config.GITHUB_MCP_SERVER_PATH
        if not shutil.which(mcp_binary):
            raise RuntimeError(
                f"GitHub MCP server binary '{mcp_binary}' not found on PATH.\n"
                "Install it from https://github.com/github/github-mcp-server\n"
                "or set USE_REMOTE_MCP=true in your .env to use the hosted server instead."
            )
        log.info("Connecting to local GitHub MCP binary: %s", mcp_binary)
        connection_params = StdioConnectionParams(
            server_params=StdioServerParameters(
                command=mcp_binary,
                args=["stdio"],
                env={
                    **os.environ,
                    "GITHUB_PERSONAL_ACCESS_TOKEN": config.GITHUB_TOKEN,
                },
            ),
            timeout=30.0,
        )

    toolset = McpToolset(connection_params=connection_params)
    try:
        tools = await toolset.get_tools()
        log.info("GitHub MCP server connected — %d tool(s) available.", len(tools))
        yield tools
    finally:
        await toolset.close()


# ── Main entry function ───────────────────────────────────────────────────────

async def run_autonomous_coding_agent(
    task: str,
    github_url: str,
    base_branch: str = "main",
) -> dict:
    """Run the autonomous coding agent against a remote GitHub repository.

    No local clone is needed.  All file reads, branch creation, commits, and
    pull-request creation are performed via the GitHub MCP server.

    Args:
        task:        Natural-language description of the coding task.
        github_url:  GitHub repo — any of:
                       • https://github.com/owner/repo
                       • git@github.com:owner/repo.git
                       • owner/repo  (plain slug)
        base_branch: Branch to branch from and target in the PR (default: "main").

    Returns:
        dict with keys: status, branch_name, pr_url, plan, summary, iterations.
    """
    owner, repo_name = _parse_github_url(github_url)
    github_repo = f"{owner}/{repo_name}"

    log_pipeline_start(
        task=task,
        repo_path=f"github.com/{github_repo}  (remote — no local clone)",
        github_repo=github_repo,
        base_branch=base_branch,
        model=config.AGENT_MODEL,
    )

    initial_state: dict[str, Any] = {
        "task": task,
        "github_url": github_url,
        "github_repo": github_repo,
        "github_owner": owner,
        "github_repo_name": repo_name,
        "base_branch": base_branch,
        # Mutable pipeline state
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

    async with _require_github_mcp() as mcp_tools:
        pipeline = build_pipeline(github_mcp_tools=mcp_tools)

        session_service = InMemorySessionService()
        runner = Runner(
            agent=pipeline,
            app_name=config.APP_NAME,
            session_service=session_service,
        )

        session = await session_service.create_session(
            app_name=config.APP_NAME,
            user_id="agent_user",
            state=initial_state,
        )

        user_message = types.Content(
            role="user",
            parts=[types.Part.from_text(text=task)],
        )

        final_response_text = ""

        async for event in runner.run_async(
            user_id="agent_user",
            session_id=session.id,
            new_message=user_message,
        ):
            log_event(event)
            if getattr(event, "is_final_response", lambda: False)() and event.content:
                for part in (event.content.parts or []):
                    if getattr(part, "text", None):
                        final_response_text = part.text

        final_session = await session_service.get_session(
            app_name=config.APP_NAME,
            user_id="agent_user",
            session_id=session.id,
        )
        final_state: dict = final_session.state if final_session else {}

        pr_url = final_state.get("pr_url", "")
        branch_name = final_state.get("branch_name", "")
        iterations = final_state.get("iteration_count", 0)
        review_approved = final_state.get("review_approved", False)

        status = "success" if (pr_url and review_approved) else (
            "partial" if branch_name else "error"
        )

        log_pipeline_end(
            status=status,
            branch=branch_name,
            pr_url=pr_url,
            iterations=iterations,
        )

        return {
            "status": status,
            "branch_name": branch_name,
            "pr_url": pr_url,
            "plan": final_state.get("plan", ""),
            "summary": final_response_text or final_state.get("commit_info", ""),
            "iterations": iterations,
        }


# ── CLI entry point ───────────────────────────────────────────────────────────

def _cli() -> None:
    """Invoke the agent from the command line:

        python main.py "<task>" https://github.com/owner/repo [--base-branch main]
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="Autonomous coding agent — plan, code, review, commit, PR (no local clone needed)."
    )
    parser.add_argument("task", help="Natural-language description of the coding task.")
    parser.add_argument(
        "github_url",
        help="GitHub repo URL or slug — e.g. https://github.com/owner/repo  or  owner/repo",
    )
    parser.add_argument("--base-branch", default="main", help="Base branch (default: main).")
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO).",
    )
    args = parser.parse_args()

    configure_logging(args.log_level)

    result = asyncio.run(
        run_autonomous_coding_agent(
            task=args.task,
            github_url=args.github_url,
            base_branch=args.base_branch,
        )
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    _cli()
