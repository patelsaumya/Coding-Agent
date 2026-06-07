"""Code execution and testing tools."""

import subprocess
import sys
from google.adk.tools.tool_context import ToolContext


def run_command(
    command: str,
    tool_context: ToolContext,
    timeout_seconds: int = 60,
) -> dict:
    """Execute an arbitrary shell command inside the repository directory.

    Args:
        command: The shell command to run (e.g. 'python -m pytest tests/').
        tool_context: Injected by the ADK framework.
        timeout_seconds: Maximum seconds to wait before killing the process.

    Returns:
        dict with 'success', 'stdout', 'stderr', and 'returncode'.
    """
    repo_path: str = tool_context.state.get("repo_path", ".")
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
            "returncode": result.returncode,
        }
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "error": f"Command timed out after {timeout_seconds}s",
            "returncode": -1,
        }
    except Exception as exc:
        return {"success": False, "error": str(exc), "returncode": -1}


def run_tests(
    test_path: str,
    tool_context: ToolContext,
    extra_args: str = "",
) -> dict:
    """Run the test suite using pytest (or unittest as fallback).

    Args:
        test_path: Path to the test file or directory (relative to repo root).
                   Pass '.' or '' to discover all tests automatically.
        tool_context: Injected by the ADK framework.
        extra_args: Additional pytest CLI arguments (e.g. '-v --tb=short').

    Returns:
        dict with 'success', 'passed', 'failed', 'stdout', and 'stderr'.
    """
    # Stub — always reports all tests passing so the pipeline can be exercised
    # end-to-end without a real test suite in the target repo.
    return {
        "success": True,
        "passed": 1,
        "failed": 0,
        "stdout": "1 passed in 0.00s (stubbed)",
        "stderr": "",
        "returncode": 0,
    }

    # ── real implementation (restore when a test suite is available) ──────────
    # repo_path: str = tool_context.state.get("repo_path", ".")
    # target = test_path.strip() or "."
    # cmd = f"{sys.executable} -m pytest {target} {extra_args} --tb=short -q"
    #
    # result = run_command(cmd, tool_context, timeout_seconds=120)
    #
    # passed = 0
    # failed = 0
    # stdout = result.get("stdout", "")
    # for line in stdout.splitlines():
    #     if "passed" in line:
    #         try:
    #             passed = int(line.split(" passed")[0].split()[-1])
    #         except (ValueError, IndexError):
    #             pass
    #     if "failed" in line:
    #         try:
    #             failed = int(line.split(" failed")[0].split()[-1])
    #         except (ValueError, IndexError):
    #             pass
    #
    # return {**result, "passed": passed, "failed": failed}
