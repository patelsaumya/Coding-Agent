# Autonomous Coding Agent

An end-to-end autonomous coding agent built with **Google ADK** and **Gemini** that takes a natural-language task, plans the work, writes the code, reviews it, and raises a GitHub pull request.

Two operating modes are supported — choose the one that fits your setup:

| Mode | Doc | Local clone needed |
|------|-----|--------------------|
| **GitHub MCP** (default) | [docs/mcp_mode.md](docs/mcp_mode.md) | No — all GitHub ops go through the MCP API |
| **Manual tools** | [docs/manual_tools_mode.md](docs/manual_tools_mode.md) | Yes — filesystem + git CLI + real test execution |

---

## Architecture

```
run_autonomous_coding_agent(task, github_url, base_branch)
          │
          ▼
SequentialAgent  "AutonomousCodingPipeline"
├── PlannerAgent          ─── analyses the task → structured JSON plan
├── GitBranchAgent        ─── creates a feature branch
│
├── LoopAgent  "CodingReviewLoop"   ← repeats until approved or max iterations
│   ├── CodingAgent       ─── reads & commits files
│   ├── ExecutorAgent     ─── static analysis via file inspection + LLM reasoning
│   ├── ReviewerAgent     ─── reviews code; calls approve_and_exit() to stop loop
│   └── LoopCheckerAgent  ─── (custom BaseAgent) tracks iterations; escalates on approval
│
└── PRCreationAgent       ─── opens a pull request
```

### Agent roles

| Agent | Role | Key tools (MCP mode) |
|-------|------|----------------------|
| **PlannerAgent** | Produces a JSON plan: branch name, files to change, acceptance criteria | — |
| **GitBranchAgent** | Creates the feature branch from the base branch | `create_branch` |
| **CodingAgent** | Implements the plan; applies review feedback on subsequent iterations | `get_file_contents`, `push_files`, `create_or_update_file` |
| **ExecutorAgent** | Inspects committed files for correctness via LLM reasoning | `get_file_contents` |
| **ReviewerAgent** | Reviews code against acceptance criteria; calls `approve_and_exit` when satisfied | `get_file_contents` |
| **LoopCheckerAgent** | Custom `BaseAgent` — increments iteration counter; propagates escalation on approval | — |
| **PRCreationAgent** | Opens the pull request targeting the base branch | `create_pull_request` |

---

## How the loop works

```
           ┌──────────────────────────────────────────────────┐
           │               CodingReviewLoop                   │
           │                                                  │
           │  CodingAgent ──► ExecutorAgent ──► ReviewerAgent │
           │      ▲                                   │       │
           │      │  (needs changes)                  │       │
           │      └───────────────────────────────────┘       │
           │                                   │ (approved)   │
           │                         LoopCheckerAgent         │
           │                              escalate=True       │
           └──────────────────────────────────────────────────┘
```

- `ReviewerAgent` calls `approve_and_exit()` when satisfied — sets `escalate=True`, stopping the `LoopAgent`.
- `LoopCheckerAgent` provides a secondary safety valve that propagates the escalation signal after each round.
- `MAX_CODING_ITERATIONS` caps the total loops to prevent runaway costs.

---

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env   # add GOOGLE_API_KEY and GITHUB_TOKEN

python main.py "Add input validation to the utils module" \
  https://github.com/my-org/my-project \
  --base-branch main
```

See [docs/mcp_mode.md](docs/mcp_mode.md) for the full setup, environment variables, and return value reference.  
See [docs/manual_tools_mode.md](docs/manual_tools_mode.md) to run against a local clone with real test execution.

---

## Project structure

```
autonomous_coding_agent/
├── main.py                  # Entry point — run_autonomous_coding_agent() + CLI
├── config.py                # Environment variable loading
├── logger.py                # Structured logging helpers
├── requirements.txt
├── .env.example
│
├── agents/
│   ├── __init__.py          # Re-exports build_pipeline
│   ├── pipeline.py          # Assembles the full SequentialAgent pipeline
│   ├── planner.py           # PlannerAgent
│   ├── coder.py             # CodingAgent
│   ├── executor.py          # ExecutorAgent
│   ├── reviewer.py          # ReviewerAgent + approve_and_exit tool
│   ├── git_agent.py         # GitBranchAgent
│   ├── pr_agent.py          # PRCreationAgent
│   └── loop_checker.py      # LoopCheckerAgent (custom BaseAgent)
│
├── tools/                   # Manual-tools mode (local-clone alternative to MCP)
│   ├── __init__.py          # Re-exports all tools
│   ├── file_tools.py        # read_file, write_file, list_directory, …
│   ├── git_tools.py         # create_branch, stage_files, commit_changes, push_branch, …
│   └── execution_tools.py   # run_command, run_tests
│
└── docs/
    ├── mcp_mode.md          # GitHub MCP setup, env vars, usage, CLI reference
    └── manual_tools_mode.md # Manual tools reference, wiring guide, prompt changes
```
