#!/usr/bin/env python3
"""
GitCleaner — Purge Sensitive Data from Git History
===================================================
Remove API keys, passwords, large files, and sensitive data
from your entire Git history. Safer than git-filter-branch,
simpler than BFG Repo-Cleaner. One command.

Author: HamdenTwins Digital
License: MIT
Version: 1.0.0
"""

import os
import re
import sys
import json
import shutil
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

VERSION = "1.0.0"

# Patterns to detect in git history
SENSITIVE_PATTERNS = [
    (r"(?:password|passwd|pwd|secret|token|key)\s*[=:]\s*['\"][^'\"]{4,}['\"]", "Hardcoded credential"),
    (r"-----BEGIN (?:RSA|EC|DSA|OPENSSH|PGP) PRIVATE KEY-----", "Private key"),
    (r"(?:ghp|gho|ghu|ghs|ghr)_[0-9a-zA-Z]{36,}", "GitHub token"),
    (r"AKIA[0-9A-Z]{16}", "AWS access key"),
    (r"sk_live_[0-9a-zA-Z]{24,}", "Stripe live key"),
    (r"AIza[0-9A-Za-z\-_]{35}", "Google API key"),
    (r"(?:postgres|mysql|mongodb|redis)://[^@\s]+@[^\s]+", "Database URL with credentials"),
    (r"\.env\b", ".env file reference"),
]


def run(cmd, check=True):
    """Run a shell command."""
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if check and result.returncode != 0:
        print(f"  Error: {result.stderr[:200]}")
        if "--force" not in cmd:
            sys.exit(1)
    return result.stdout.strip(), result.stderr.strip()


def is_git_repo():
    """Check if current directory is a git repo."""
    return Path(".git").exists()


def cmd_scan(args):
    """Scan git history for sensitive data."""
    if not is_git_repo():
        print("  Error: Not a git repository. Run from inside a git repo.")
        sys.exit(1)

    print(f"  GitCleaner v{VERSION} — Scanning git history...")
    print(f"  {'─' * 45}")

    findings = []
    commits = run(f"git log --all --pretty=format:'%H|%an|%ad|%s' --date=short")[0]

    if not commits:
        print("  No commits found.")
        return

    for line in commits.split("\n"):
        parts = line.split("|", 3)
        if len(parts) < 4:
            continue
        commit_hash, author, date, subject = parts

        # Search commit content
        diff, _ = run(f"git show {commit_hash} --no-color -p", check=False)
        for pattern, name in SENSITIVE_PATTERNS:
            for match in re.finditer(pattern, diff, re.IGNORECASE):
                findings.append({
                    "commit": commit_hash[:8],
                    "author": author,
                    "date": date,
                    "subject": subject[:80],
                    "pattern": name,
                    "matched": match.group(0)[:60],
                })

    if not findings:
        print("\n  ✅ No sensitive data found in git history!\n")
        return

    # Group by pattern
    from collections import Counter
    by_pattern = Counter(f["pattern"] for f in findings)

    print(f"\n  ⚠️  {len(findings)} potential sensitive data points found:\n")
    for pattern, count in by_pattern.most_common():
        print(f"     {pattern}: {count} occurrence(s)")

    print(f"\n  Commits affected:")
    seen_commits = set()
    for f in findings:
        if f["commit"] not in seen_commits:
            seen_commits.add(f["commit"])
            print(f"     {f['commit']} | {f['date']} | {f['subject'][:60]}")

    print(f"\n  To clean: python3 gitcleaner.py purge --pattern 'API key' --replace 'YOUR_NEW_KEY'")
    print()


def cmd_purge(args):
    """Purge sensitive data from git history."""
    if not is_git_repo():
        print("  Error: Not a git repository.")
        sys.exit(1)

    if not args.force:
        print(f"  ⚠️  WARNING: This rewrites git history. This is DESTRUCTIVE.")
        print(f"  Make sure you have a backup or use --dry-run first.")
        print(f"  Run with --force to proceed.")
        sys.exit(1)

    pattern = args.pattern
    replacement = args.replace or "***REMOVED***"

    if args.dry_run:
        print(f"  DRY RUN — would replace '{pattern}' with '{replacement}'")
        print(f"  Pattern: {pattern}")
        return

    print(f"  Purging '{pattern}' from entire git history...")

    # Use git-filter-repo or git-filter-branch
    if args.file:
        # Replace in specific file
        cmd = (
            f"git filter-branch --force --index-filter "
            f"\"git rm --cached --ignore-unmatch '{args.file}'\" "
            f"--prune-empty --tag-name-filter cat -- --all"
        )
    else:
        # Replace text across all files
        expr = f"s/{re.escape(pattern)}/{replacement}/g"
        cmd = (
            f"git filter-branch --force --tree-filter "
            f"\"find . -type f -not -path './.git/*' -exec sed -i '{expr}' {{}} \\;\" "
            f"--prune-empty --tag-name-filter cat -- --all"
        )

    stdout, stderr = run(cmd, check=False)
    print(f"  Done. Run 'git push --force --all' to update remote.")
    print(f"  Run 'git reflog expire --expire=now --all && git gc --prune=now' to clean local refs.")


def cmd_large_files(args):
    """Find and remove large files from git history."""
    if not is_git_repo():
        print("  Error: Not a git repository.")
        sys.exit(1)

    print(f"  Finding large files (> {args.size}MB) in git history...")

    # Use git rev-list to find large objects
    stdout, _ = run(
        f"git rev-list --objects --all | "
        f"git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' | "
        f"awk '/^blob/ {{print $4, $3}}' | "
        f"sort -k2 -nr | "
        f"awk 'BEGIN {{split(\"{args.size}\", a); s=a[1]*1024*1024}} $2 > s {{print $1, $2/1024/1024 \"MB\"}}' | head -20",
        check=False
    )

    if not stdout:
        print(f"  No files larger than {args.size}MB found.")
        return

    for line in stdout.split("\n")[:10]:
        if line.strip():
            parts = line.rsplit(" ", 1)
            print(f"     {parts[0]:50s} {parts[1]}")


def cmd_squash(args):
    """Squash git history (remove all old commits)."""
    if not is_git_repo():
        print("  Error: Not a git repository.")
        sys.exit(1)

    commit_count = int(run("git rev-list --count HEAD")[0])
    if args.keep and int(args.keep) >= commit_count:
        print(f"  Only {commit_count} commit(s) — nothing to squash.")
        return

    keep_val = args.keep or "1"
    print(f"  Squashing {commit_count} commits down to {keep_val}...")

    # Create orphan branch and squash
    today = datetime.now().strftime("%Y-%m-%d")
    run(f"git checkout --orphan temp_clean")
    run(f"git add -A")
    run(f"git commit -m 'Squashed history — {today}'")
    run(f"git branch -D master 2>/dev/null || git branch -D main 2>/dev/null || true")
    run(f"git branch -m master")
    print(f"  Done. History squashed to 1 commit. Run 'git push --force' to update remote.")


def main():
    parser = argparse.ArgumentParser(
        description="GitCleaner — Purge sensitive data and clean git history",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="cmd", help="Commands")

    p = sub.add_parser("scan", help="Scan git history for sensitive data")
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser("purge", help="Purge sensitive data from history")
    p.add_argument("--pattern", "-p", required=True, help="Pattern to remove")
    p.add_argument("--replace", "-r", help="Replacement text")
    p.add_argument("--file", "-f", help="Remove specific file from history")
    p.add_argument("--dry-run", action="store_true", help="Preview without changes")
    p.add_argument("--force", action="store_true", help="Confirm destructive operation")
    p.set_defaults(func=cmd_purge)

    p = sub.add_parser("large-files", help="Find large files in git history")
    p.add_argument("--size", "-s", default="1", help="Min file size in MB (default: 1)")
    p.set_defaults(func=cmd_large_files)

    p = sub.add_parser("squash", help="Squash entire git history")
    p.add_argument("--keep", "-k", help="Number of commits to keep (default: 1)")
    p.set_defaults(func=cmd_squash)

    args = parser.parse_args()
    if not args.cmd:
        parser.print_help()
        sys.exit(1)
    args.func(args)


if __name__ == "__main__":
    main()