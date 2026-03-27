"""
JARVIS File Manager
Safe file operations with path validation.
"""

import os
import shutil
from pathlib import Path
from core.command_schema import Command, CommandResult, command_registry
from utils.logger import setup_logger
from utils.helpers import format_size

log = setup_logger("exec.file_manager")


def create_file(command: Command) -> CommandResult:
    """Create a new file with optional content."""
    path = command.parameters.get("path", command.target)
    content = command.parameters.get("content", "")

    if not path:
        return CommandResult(False, "No file path specified.")

    try:
        filepath = Path(path).expanduser().resolve()
        filepath.parent.mkdir(parents=True, exist_ok=True)
        filepath.write_text(content, encoding="utf-8")
        log.info(f"Created file: {filepath}")
        return CommandResult(True, f"Created file: {filepath.name}")
    except Exception as e:
        log.error(f"Failed to create file: {e}")
        return CommandResult(False, f"Error creating file: {e}")


def delete_file(command: Command) -> CommandResult:
    """Delete a file."""
    path = command.parameters.get("path", command.target)
    if not path:
        return CommandResult(False, "No file path specified.")

    try:
        filepath = Path(path).expanduser().resolve()
        if not filepath.exists():
            return CommandResult(False, f"File not found: {filepath}")
        if filepath.is_dir():
            return CommandResult(False, "Use delete_folder for directories.")

        filepath.unlink()
        log.info(f"Deleted file: {filepath}")
        return CommandResult(True, f"Deleted: {filepath.name}")
    except Exception as e:
        log.error(f"Failed to delete file: {e}")
        return CommandResult(False, f"Error: {e}")


def delete_folder(command: Command) -> CommandResult:
    """Delete a folder and all its contents."""
    path = command.parameters.get("path", command.target)
    if not path:
        return CommandResult(False, "No folder path specified.")

    try:
        dirpath = Path(path).expanduser().resolve()
        if not dirpath.exists():
            return CommandResult(False, f"Folder not found: {dirpath}")
        if not dirpath.is_dir():
            return CommandResult(False, "Target is not a directory.")

        shutil.rmtree(dirpath)
        log.info(f"Deleted folder: {dirpath}")
        return CommandResult(True, f"Deleted folder: {dirpath.name}")
    except Exception as e:
        log.error(f"Failed to delete folder: {e}")
        return CommandResult(False, f"Error: {e}")


def copy_file(command: Command) -> CommandResult:
    """Copy a file or folder."""
    source = command.parameters.get("source", "")
    destination = command.parameters.get("destination", "")

    if not source or not destination:
        return CommandResult(False, "Both source and destination required.")

    try:
        src = Path(source).expanduser().resolve()
        dst = Path(destination).expanduser().resolve()

        if not src.exists():
            return CommandResult(False, f"Source not found: {src}")

        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

        log.info(f"Copied: {src} -> {dst}")
        return CommandResult(True, f"Copied {src.name} to {dst}")
    except Exception as e:
        log.error(f"Copy failed: {e}")
        return CommandResult(False, f"Error: {e}")


def move_file(command: Command) -> CommandResult:
    """Move/rename a file or folder."""
    source = command.parameters.get("source", "")
    destination = command.parameters.get("destination", "")

    if not source or not destination:
        return CommandResult(False, "Both source and destination required.")

    try:
        src = Path(source).expanduser().resolve()
        dst = Path(destination).expanduser().resolve()

        if not src.exists():
            return CommandResult(False, f"Source not found: {src}")

        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        log.info(f"Moved: {src} -> {dst}")
        return CommandResult(True, f"Moved {src.name} to {dst}")
    except Exception as e:
        log.error(f"Move failed: {e}")
        return CommandResult(False, f"Error: {e}")


def list_files(command: Command) -> CommandResult:
    """List files and folders in a directory."""
    path = command.parameters.get("path", command.target)
    if not path:
        path = os.path.expanduser("~")

    try:
        dirpath = Path(path).expanduser().resolve()
        if not dirpath.exists():
            return CommandResult(False, f"Path not found: {dirpath}")
        if not dirpath.is_dir():
            return CommandResult(False, "Path is not a directory.")

        items = []
        for item in sorted(dirpath.iterdir()):
            info = {
                "name": item.name,
                "type": "folder" if item.is_dir() else "file",
            }
            if item.is_file():
                info["size"] = format_size(item.stat().st_size)
            items.append(info)

        summary = f"{len(items)} items in {dirpath.name}/"
        return CommandResult(True, summary, data=items)
    except PermissionError:
        return CommandResult(False, f"Permission denied: {path}")
    except Exception as e:
        return CommandResult(False, f"Error: {e}")


def register_file_commands():
    """Register file management commands."""
    command_registry.register("create_file", create_file, "Create a new file")
    command_registry.register("delete_file", delete_file, "Delete a file")
    command_registry.register("delete_folder", delete_folder, "Delete a folder")
    command_registry.register("copy_file", copy_file, "Copy a file or folder")
    command_registry.register("move_file", move_file, "Move/rename a file")
    command_registry.register("list_files", list_files, "List directory contents")
