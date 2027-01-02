"""Read-only KYM CORE host preflight checks.

This utility performs local inspection only. It never installs, writes, starts,
restarts, contacts a network service, or prints environment variable values.
"""
from __future__ import annotations

import argparse
import os
import stat
import subprocess
import sys
from pathlib import Path


def check_python() -> tuple[str, str]:
    return ("PASS", f"Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")


def check_environment(names: tuple[str, ...], environ=None) -> tuple[str, str]:
    env = os.environ if environ is None else environ
    missing = [name for name in names if not env.get(name)]
    if missing:
        return ("WARN", "Missing required variable names: " + ", ".join(missing))
    return ("PASS", "Required variable names are present; values were not inspected or displayed")


def _first_symlink_component(path: Path) -> Path | None:
    """Return the first symlink in the lexical absolute path, without resolving it."""
    candidate = path.expanduser()
    if not candidate.is_absolute():
        candidate = Path.cwd() / candidate
    current = Path(candidate.anchor)
    for part in candidate.parts[1:]:
        current = current / part
        try:
            if stat.S_ISLNK(current.lstat().st_mode):
                return current
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise OSError(f"Cannot safely inspect runtime path component {current}: {exc}") from exc
    return None


def check_runtime_directory(path: str | Path) -> tuple[str, str]:
    candidate = Path(path).expanduser()
    try:
        symlink = _first_symlink_component(candidate)
    except OSError as exc:
        return ("FAIL", f"Runtime path safety could not be verified: {exc}")
    if symlink is not None:
        return ("FAIL", f"Runtime path contains a symbolic-link component: {symlink}")
    if not candidate.exists():
        return ("WARN", f"Runtime directory does not exist: {candidate}")
    if not candidate.is_dir():
        return ("FAIL", f"Runtime path is not a directory: {candidate}")
    if not os.access(candidate, os.R_OK | os.X_OK):
        return ("FAIL", f"Runtime directory is not readable/searchable: {candidate}")
    return ("PASS", f"Runtime directory exists and is readable: {candidate}")


def check_runtime_permissions(path: str | Path) -> tuple[str, str]:
    """Check ownership and write exposure without changing filesystem state."""
    candidate = Path(path).expanduser()
    try:
        symlink = _first_symlink_component(candidate)
        if symlink is not None:
            return ("FAIL", f"Runtime path contains a symbolic-link component: {symlink}")
        metadata = candidate.stat()
        mode = stat.S_IMODE(metadata.st_mode)
        current_uid = os.geteuid()
    except OSError as exc:
        return ("FAIL", f"Runtime ownership and permissions could not be verified: {exc}")
    except AttributeError:
        return ("WARN", "Runtime ownership and permissions are unsupported on this platform")

    if mode & 0o022:
        return ("FAIL", f"Runtime directory is group- or world-writable (mode {mode:04o})")
    if current_uid == 0:
        return ("WARN", "Preflight is running as root; use a dedicated non-root runtime identity")
    if metadata.st_uid != current_uid:
        return ("WARN", "Runtime directory is not owned by the current runtime identity")
    return ("PASS", f"Runtime ownership and permissions are restrictive (mode {mode:04o})")


def check_git_branch(path: str | Path) -> tuple[str, str]:
    """Inspect a development checkout only; never infer it from runtime_dir."""
    try:
        result = subprocess.run(
            ["git", "-C", str(path), "branch", "--show-current"],
            check=True, capture_output=True, text=True, timeout=3,
        )
    except (OSError, subprocess.SubprocessError):
        return ("WARN", "Git branch could not be determined")
    branch = result.stdout.strip()
    if not branch:
        return ("WARN", "Repository is in detached-HEAD state or has no current branch")
    if branch in {"main", "master"}:
        return ("WARN", f"Current branch is protected: {branch}; no changes were made")
    return ("PASS", f"Current branch: {branch}")


def run_checks(
    runtime_dir: str | Path,
    required_env: tuple[str, ...] = (),
    repo_dir: str | Path | None = None,
) -> list[tuple[str, str]]:
    """Inspect runtime separately from an optional development checkout.

    Git branch status is omitted unless repo_dir is explicitly supplied. This
    avoids treating a runtime directory as a Git checkout or probing production.
    """
    results = [
        check_python(),
        check_environment(required_env),
        check_runtime_directory(runtime_dir),
        check_runtime_permissions(runtime_dir),
    ]
    if repo_dir is not None:
        results.append(check_git_branch(repo_dir))
    return results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-dir", default=".", help="Existing runtime directory to inspect")
    parser.add_argument(
        "--repo-dir", help="Optional development checkout to inspect; never defaults to runtime-dir"
    )
    parser.add_argument(
        "--require-env", action="append", default=[],
        metavar="NAME", help="Check that an environment variable is set (value never shown)",
    )
    args = parser.parse_args(argv)
    results = run_checks(args.runtime_dir, tuple(args.require_env), args.repo_dir)
    for status, message in results:
        print(f"{status}: {message}")
    return 1 if any(status == "FAIL" for status, _ in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
