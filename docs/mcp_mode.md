# GitHub MCP Mode

All GitHub operations (read files, create branches, commit, open PRs) go through the **GitHub MCP server** — no local clone needed.

---

## Connection modes

Two transports are available, controlled by `USE_REMOTE_MCP` in your `.env`.

### Remote (default — recommended)

Connects to GitHub's hosted MCP endpoint using your `GITHUB_TOKEN` as a Bearer token.  No binary installation required.

```
USE_REMOTE_MCP=true
GITHUB_MCP_REMOTE_URL=https://api.githubcopilot.com/mcp/
```

### Local binary

Spawns a locally-installed `github-mcp-server` binary via stdio.

```
USE_REMOTE_MCP=false
GITHUB_MCP_SERVER_PATH=github-mcp-server   # path to the binary
```

Install from [github/github-mcp-server](https://github.com/github/github-mcp-server):

```bash
go install github.com/github/github-mcp-server@latest
```

---

## Setup

### 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
# Edit .env with your keys
```

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GOOGLE_API_KEY` | Yes | — | Google AI Studio API key |
| `GITHUB_TOKEN` | Yes | — | GitHub PAT with `repo` and `read:org` scopes |
| `GEMINI_MODEL` | No | `gemini-2.5-flash` | Gemini model to use |
| `USE_REMOTE_MCP` | No | `true` | `true` = remote hosted server, `false` = local binary |
| `GITHUB_MCP_REMOTE_URL` | No | `https://api.githubcopilot.com/mcp/` | Remote MCP endpoint (change for GitHub Enterprise) |
| `GITHUB_MCP_SERVER_PATH` | No | `github-mcp-server` | Path to local binary (only when `USE_REMOTE_MCP=false`) |
| `MAX_CODING_ITERATIONS` | No | `5` | Max coding → review loops before giving up |

#### GitHub token scopes

- `repo` — read/write files, create branches, open pull requests
- `read:org` — required by some GitHub MCP toolsets

---

## Usage

### As a Python function

```python
import asyncio
from main import run_autonomous_coding_agent

result = asyncio.run(
    run_autonomous_coding_agent(
        task="Add input validation and type hints to the utils module",
        github_url="https://github.com/my-org/my-project",
        base_branch="main",
    )
)

print(result["pr_url"])      # https://github.com/my-org/my-project/pull/42
print(result["status"])      # success | partial | error
print(result["branch_name"]) # feat/add-input-validation-…
print(result["iterations"])  # number of coding loops performed
```

The `github_url` argument accepts any of these formats:

```
https://github.com/owner/repo
https://github.com/owner/repo.git
git@github.com:owner/repo.git
owner/repo
```

### From the CLI

```bash
python main.py \
  "Add input validation and type hints to the utils module" \
  https://github.com/my-org/my-project \
  --base-branch main
```

Full CLI options:

```
usage: main.py [-h] [--base-branch BASE_BRANCH] [--log-level {DEBUG,INFO,WARNING,ERROR}]
               task github_url

positional arguments:
  task            Natural-language description of the coding task
  github_url      GitHub repo URL or slug (e.g. https://github.com/owner/repo)

options:
  --base-branch   Branch to target in the PR (default: main)
  --log-level     Logging verbosity (default: INFO)
```

### Return value

| Key | Type | Description |
|-----|------|-------------|
| `status` | `str` | `"success"` (PR opened + approved), `"partial"` (branch created, no PR), `"error"` |
| `branch_name` | `str` | Feature branch created for this task |
| `pr_url` | `str` | URL of the opened pull request (empty on error) |
| `plan` | `str` | JSON plan produced by PlannerAgent |
| `summary` | `str` | Short summary of changes made |
| `iterations` | `int` | Number of coding → review loops performed |
