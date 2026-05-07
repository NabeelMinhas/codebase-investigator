from __future__ import annotations

import json
import os
import shutil
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

from ..core.config import DEFAULT_MAX_FILE_BYTES, REPOS_DIR
from ..models import RepoSession

IGNORED_DIRS = {
    ".git",
    ".next",
    "node_modules",
    "dist",
    "build",
    ".venv",
    "venv",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".turbo",
    "coverage",
}

ALLOWED_SUFFIXES = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".json",
    ".md",
    ".yml",
    ".yaml",
    ".toml",
    ".ini",
    ".sql",
    ".sh",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".swift",
    ".rb",
    ".php",
    ".txt",
}


def clone_repository(repo_url: str) -> RepoSession:
    REPOS_DIR.mkdir(parents=True, exist_ok=True)
    session_id = str(uuid.uuid4())
    repo_name = repo_url.rstrip("/").split("/")[-1].removesuffix(".git")
    destination = REPOS_DIR / session_id
    subprocess.run(
        ["git", "clone", "--depth", "1", repo_url, str(destination)],
        check=True,
        capture_output=True,
        text=True,
    )
    commit_sha = _git_output(destination, ["git", "rev-parse", "HEAD"])
    default_branch = _git_output(destination, ["git", "rev-parse", "--abbrev-ref", "HEAD"])
    return RepoSession(
        id=session_id,
        repo_url=repo_url,
        repo_name=repo_name,
        local_path=str(destination),
        commit_sha=commit_sha,
        default_branch=default_branch,
        created_at=datetime.now(timezone.utc),
    )


def _git_output(repo_dir: Path, command: list[str]) -> str:
    return (
        subprocess.run(command, cwd=repo_dir, check=True, capture_output=True, text=True)
        .stdout.strip()
    )


def iter_repo_files(repo_path: str) -> list[Path]:
    root = Path(repo_path)
    files: list[Path] = []
    for current_root, dirs, filenames in os.walk(root):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        for filename in filenames:
            path = Path(current_root) / filename
            if path.suffix.lower() not in ALLOWED_SUFFIXES:
                continue
            if path.stat().st_size > DEFAULT_MAX_FILE_BYTES:
                continue
            files.append(path)
    return files


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def chunk_repository(repo_path: str) -> list[dict]:
    chunks: list[dict] = []
    for path in iter_repo_files(repo_path):
        rel_path = str(path.relative_to(repo_path))
        lines = load_text(path).splitlines()
        if not lines:
            continue
        chunk_size = 80
        overlap = 10
        start = 0
        while start < len(lines):
            end = min(len(lines), start + chunk_size)
            snippet = "\n".join(lines[start:end]).strip()
            if snippet:
                chunks.append(
                    {
                        "id": f"{rel_path}:{start + 1}-{end}",
                        "file_path": rel_path,
                        "start_line": start + 1,
                        "end_line": end,
                        "content": snippet,
                    }
                )
            if end == len(lines):
                break
            start = max(end - overlap, start + 1)
    return chunks


def write_index(repo_path: str, chunks: list[dict]) -> Path:
    index_path = Path(repo_path) / ".investigator_index.json"
    index_path.write_text(json.dumps(chunks, ensure_ascii=True), encoding="utf-8")
    return index_path


def read_index(repo_path: str) -> list[dict]:
    index_path = Path(repo_path) / ".investigator_index.json"
    return json.loads(index_path.read_text(encoding="utf-8"))


def reset_repo(path: str) -> None:
    shutil.rmtree(path, ignore_errors=True)

