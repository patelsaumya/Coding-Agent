"""File system tools for reading, writing, and managing files in the target repository."""

import os
from pathlib import Path
from google.adk.tools.tool_context import ToolContext


def _resolve_path(file_path: str, tool_context: ToolContext) -> str:
    """Resolve a relative path against the repository root stored in session state."""
    repo_path = tool_context.state.get("repo_path", ".")
    if os.path.isabs(file_path):
        return file_path
    return str(Path(repo_path) / file_path)


def read_file(file_path: str, tool_context: ToolContext) -> dict:
    """Read the full contents of a file.

    Args:
        file_path: Path to the file, relative to the repository root or absolute.
        tool_context: Injected by the ADK framework.

    Returns:
        dict with 'success', 'content' (str), and 'path' keys.
    """
    full_path = _resolve_path(file_path, tool_context)
    try:
        with open(full_path, "r", encoding="utf-8") as fh:
            content = fh.read()
        return {"success": True, "content": content, "path": full_path}
    except FileNotFoundError:
        return {"success": False, "error": f"File not found: {full_path}"}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


def write_file(file_path: str, content: str, tool_context: ToolContext) -> dict:
    """Write (or overwrite) a file with the given content, creating parent directories as needed.

    Args:
        file_path: Destination path relative to the repository root or absolute.
        content: The text content to write.
        tool_context: Injected by the ADK framework.

    Returns:
        dict with 'success' and 'path' keys.
    """
    full_path = _resolve_path(file_path, tool_context)
    try:
        os.makedirs(os.path.dirname(full_path) or ".", exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as fh:
            fh.write(content)
        return {"success": True, "path": full_path}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


def list_directory(directory_path: str, tool_context: ToolContext) -> dict:
    """List all files and subdirectories inside a directory (non-recursive).

    Args:
        directory_path: Directory path relative to the repository root or absolute.
        tool_context: Injected by the ADK framework.

    Returns:
        dict with 'success', 'entries' (list of names), and 'path' keys.
    """
    full_path = _resolve_path(directory_path, tool_context)
    try:
        entries = os.listdir(full_path)
        annotated = []
        for entry in sorted(entries):
            entry_path = os.path.join(full_path, entry)
            annotated.append(
                {"name": entry, "type": "directory" if os.path.isdir(entry_path) else "file"}
            )
        return {"success": True, "path": full_path, "entries": annotated}
    except FileNotFoundError:
        return {"success": False, "error": f"Directory not found: {full_path}"}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


def create_directory(directory_path: str, tool_context: ToolContext) -> dict:
    """Create a directory and any required parent directories.

    Args:
        directory_path: Path relative to the repository root or absolute.
        tool_context: Injected by the ADK framework.

    Returns:
        dict with 'success' and 'path' keys.
    """
    full_path = _resolve_path(directory_path, tool_context)
    try:
        os.makedirs(full_path, exist_ok=True)
        return {"success": True, "path": full_path}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


def delete_file(file_path: str, tool_context: ToolContext) -> dict:
    """Delete a file.

    Args:
        file_path: Path relative to the repository root or absolute.
        tool_context: Injected by the ADK framework.

    Returns:
        dict with 'success' and 'path' keys.
    """
    full_path = _resolve_path(file_path, tool_context)
    try:
        os.remove(full_path)
        return {"success": True, "path": full_path}
    except FileNotFoundError:
        return {"success": False, "error": f"File not found: {full_path}"}
    except Exception as exc:
        return {"success": False, "error": str(exc)}
