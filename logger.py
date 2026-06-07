"""Structured logging helpers for the autonomous coding agent pipeline."""

from __future__ import annotations

import logging
from typing import Any

_log = logging.getLogger("agent.pipeline")


def configure_logging(level: str = "INFO") -> None:
    """Configure root logging once (idempotent for repeated calls)."""
    numeric = getattr(logging, level.upper(), logging.INFO)
    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(
            level=numeric,
            format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    else:
        root.setLevel(numeric)


def log_pipeline_start(
    *,
    task: str,
    repo_path: str,
    github_repo: str,
    base_branch: str,
    model: str,
) -> None:
    _log.info(
        "Pipeline start — repo=%s base=%s model=%s task=%s",
        github_repo,
        base_branch,
        model,
        task[:200] + ("…" if len(task) > 200 else ""),
    )
    _log.debug("repo_path=%s", repo_path)


def log_event(event: Any) -> None:
    """Log a single ADK runner event at DEBUG (skip noisy empty events)."""
    if not _log.isEnabledFor(logging.DEBUG):
        return
    author = getattr(event, "author", None) or getattr(event, "agent_name", None)
    action = getattr(event, "actions", None)
    parts = []
    if author:
        parts.append(f"author={author}")
    if action is not None:
        parts.append(f"actions={action}")
    if getattr(event, "content", None) and getattr(event.content, "parts", None):
        parts.append("has_content=True")
    if parts:
        _log.debug("event %s", " ".join(parts))


def log_pipeline_end(
    *,
    status: str,
    branch: str,
    pr_url: str,
    iterations: int,
) -> None:
    _log.info(
        "Pipeline end — status=%s branch=%s iterations=%s pr_url=%s",
        status,
        branch or "(none)",
        iterations,
        pr_url or "(none)",
    )
