import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
# Alias used throughout agent modules
AGENT_MODEL: str = GEMINI_MODEL

GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
GITHUB_TOKEN: str = os.getenv("GITHUB_TOKEN", "")

# ── GitHub MCP server settings ────────────────────────────────────────────────
# Set USE_REMOTE_MCP=true to connect to GitHub's hosted MCP endpoint instead
# of a locally-installed binary.
USE_REMOTE_MCP: bool = os.getenv("USE_REMOTE_MCP", "true").lower() in ("1", "true", "yes")

# Remote endpoint (GitHub's official hosted MCP server)
GITHUB_MCP_REMOTE_URL: str = os.getenv(
    "GITHUB_MCP_REMOTE_URL",
    "https://api.githubcopilot.com/mcp/",
)

# Local binary path (only used when USE_REMOTE_MCP=false)
GITHUB_MCP_SERVER_PATH: str = os.getenv("GITHUB_MCP_SERVER_PATH", "github-mcp-server")

MAX_CODING_ITERATIONS: int = int(os.getenv("MAX_CODING_ITERATIONS", "5"))

APP_NAME: str = "autonomous_coding_agent"
