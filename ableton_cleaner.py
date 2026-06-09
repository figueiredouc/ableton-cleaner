#!/usr/bin/env python3
"""
ableton_cleaner.py — scan and clean all Ableton Live traces from macOS.

Usage:
  python3 ableton_cleaner.py scan
  python3 ableton_cleaner.py clean [--permanent] [--yes]
"""

import argparse
import glob
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

HOME = Path.home()

# (category, glob_pattern, is_user_data, needs_sudo)
SCAN_PATTERNS = [
    ("APP",           "/Applications/Ableton Live*.app",                     False, False),
    ("PREFS",         str(HOME / "Library/Preferences/com.ableton.*"),        False, False),
    ("APP SUPPORT",   str(HOME / "Library/Application Support/Ableton"),      False, False),
    ("CACHE",         str(HOME / "Library/Caches/com.ableton.*"),             False, False),
    ("LOGS",          str(HOME / "Library/Logs/Ableton"),                     False, False),
    ("LAUNCH AGENTS", str(HOME / "Library/LaunchAgents/com.ableton.*"),       False, False),
    ("CONTAINERS",    str(HOME / "Library/Containers/com.ableton.*"),         False, False),
    ("GROUP CONT.",   str(HOME / "Library/Group Containers/com.ableton.*"),   False, False),
    ("RECEIPTS",      "/var/db/receipts/com.ableton.*",                       False, True),
    ("USER DATA",     str(HOME / "Music/Ableton"),                            True,  False),
]


@dataclass
class FoundItem:
    path: Path
    category: str
    is_user_data: bool
    needs_sudo: bool
    size_bytes: int
    size_str: str


def human_size(n: int) -> str:
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024


def get_size(path: Path) -> tuple[int, str]:
    try:
        result = subprocess.run(
            ["du", "-sk", str(path)],
            capture_output=True, text=True, timeout=60
        )
        if result.returncode == 0:
            kb = int(result.stdout.split()[0])
            return kb * 1024, human_size(kb * 1024)
    except Exception:
        pass
    return 0, "? B"


def find_pkgutil_packages() -> list[str]:
    try:
        result = subprocess.run(
            ["pkgutil", "--pkgs"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            return [p for p in result.stdout.strip().split("\n") if "ableton" in p.lower()]
    except Exception:
        pass
    return []


def find_items() -> tuple[list[FoundItem], list[str]]:
    items = []
    for category, pattern, is_user_data, needs_sudo in SCAN_PATTERNS:
        for match in glob.glob(pattern):
            p = Path(match)
            if p.exists():
                size_bytes, size_str = get_size(p)
                items.append(FoundItem(
                    path=p,
                    category=category,
                    is_user_data=is_user_data,
                    needs_sudo=needs_sudo,
                    size_bytes=size_bytes,
                    size_str=size_str,
                ))
    pkgutil_packages = find_pkgutil_packages()
    return items, pkgutil_packages


def move_to_trash(path: Path) -> bool:
    # osascript is the correct macOS trash API
    script = f'tell application "Finder" to delete POSIX file "{path}"'
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    if result.returncode == 0:
        return True
    # Fallback: manual move to ~/.Trash/
    try:
        dest = HOME / ".Trash" / path.name
        counter = 1
        while dest.exists():
            dest = HOME / ".Trash" / f"{path.stem}_{counter}{path.suffix}"
            counter += 1
        shutil.move(str(path), str(dest))
        return True
    except Exception as e:
        print(f"    ERROR: {e}", file=sys.stderr)
        return False


def delete_permanently(path: Path, needs_sudo: bool) -> bool:
    cmd = ["sudo", "rm", "-rf", str(path)] if needs_sudo else ["rm", "-rf", str(path)]
    result = subprocess.run(cmd)
    return result.returncode == 0


def remove_item(item: FoundItem, permanent: bool) -> bool:
    # Items needing sudo cannot be trashed via Finder — always delete permanently
    if item.needs_sudo or permanent:
        return delete_permanently(item.path, item.needs_sudo)
    return move_to_trash(item.path)


def forget_pkgutil_packages(packages: list[str]) -> int:
    errors = 0
    for pkg in packages:
        print(f"  Forgetting {pkg}...", end=" ", flush=True)
        result = subprocess.run(["sudo", "pkgutil", "--forget", pkg], capture_output=True)
        if result.returncode == 0:
            print("✓")
        else:
            print("✗")
            errors += 1
    return errors


def cmd_scan(_args):
    print("Scanning for Ableton Live traces...\n")
    items, pkgutil_packages = find_items()

    if not items and not pkgutil_packages:
        print("No Ableton Live traces found.")
        return

    app_items = [i for i in items if not i.is_user_data]
    user_items = [i for i in items if i.is_user_data]

    col_cat = 14
    col_path = 58
    col_size = 10
    sep = "─" * (col_cat + col_path + col_size + 6)

    def row(category, path, size, note=""):
        suffix = f"  [{note}]" if note else ""
        return f"  {category:<{col_cat}} {str(path):<{col_path}} {size:>{col_size}}{suffix}"

    if app_items:
        print("[APP FILES]")
        print(sep)
        for item in app_items:
            note = "sudo" if item.needs_sudo else ""
            print(row(item.category, item.path, item.size_str, note))

    if pkgutil_packages:
        print("\n[RECEIPTS REGISTRY]  (requires sudo to remove)")
        print(sep)
        for pkg in pkgutil_packages:
            print(row("PKGUTIL", pkg, "", "sudo"))

    if user_items:
        print("\n[USER DATA]")
        print(sep)
        for item in user_items:
            print(row(item.category, item.path, item.size_str))

    total_bytes = sum(i.size_bytes for i in items)
    total_count = len(items) + len(pkgutil_packages)
    print(f"\n{'─' * (col_cat + col_path + col_size + 6)}")
    print(f"  Total: {human_size(total_bytes)} across {total_count} items\n")


def cmd_clean(args):
    print("Scanning for Ableton Live traces...\n")
    items, pkgutil_packages = find_items()

    if not items and not pkgutil_packages:
        print("No Ableton Live traces found.")
        return

    total_bytes = sum(i.size_bytes for i in items)
    total_count = len(items) + len(pkgutil_packages)
    action = "permanently delete" if args.permanent else "move to Trash"

    # sudo items always get permanently deleted regardless of --permanent
    sudo_items = [i for i in items if i.needs_sudo]
    if sudo_items and not args.permanent:
        print(f"Note: {len(sudo_items)} item(s) requiring sudo will be permanently deleted (cannot trash system files).\n")

    print(f"Found {total_count} items ({human_size(total_bytes)}).")

    if not args.yes:
        try:
            answer = input(f"{action.capitalize()} all? [y/N] ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print("\nAborted.")
            return
        if answer != "y":
            print("Aborted.")
            return

    print()
    errors = 0
    for item in items:
        print(f"  {item.path}...", end=" ", flush=True)
        ok = remove_item(item, args.permanent)
        print("✓" if ok else "✗")
        if not ok:
            errors += 1

    if pkgutil_packages:
        print()
        errors += forget_pkgutil_packages(pkgutil_packages)

    print()
    if errors:
        print(f"Done with {errors} error(s).")
    else:
        freed = human_size(total_bytes)
        print(f"Done. Freed ~{freed}.")


def main():
    parser = argparse.ArgumentParser(
        prog="ableton_cleaner",
        description="Scan and clean all Ableton Live traces from macOS.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("scan", help="List all Ableton Live traces found on this system")

    clean_p = sub.add_parser("clean", help="Remove all Ableton Live traces")
    clean_p.add_argument(
        "--permanent",
        action="store_true",
        help="Delete permanently instead of moving to Trash",
    )
    clean_p.add_argument(
        "--yes", "-y",
        action="store_true",
        help="Skip confirmation prompt",
    )

    args = parser.parse_args()

    if args.command == "scan":
        cmd_scan(args)
    elif args.command == "clean":
        cmd_clean(args)


if __name__ == "__main__":
    main()
