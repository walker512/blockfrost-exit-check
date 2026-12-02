"""Inventory Blockfrost migration touchpoints in a local source tree."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

MAX_FILE = 256 * 1024
MAX_TOTAL = 16 * 1024 * 1024
MAX_FILES = 1500
MAX_ENTRIES = 12000
MAX_FINDINGS = 2000
MAX_DEPTH = 24
EXTENSIONS = {".cjs", ".go", ".java", ".js", ".json", ".kt", ".mjs", ".py",
              ".rs", ".sh", ".toml", ".ts", ".tsx", ".yaml", ".yml"}
SKIP = {"node_modules", "dist", "build", "vendor", "target", "__pycache__", "coverage"}
RULES = {
    "cardano_mainnet": r"\bcardano-mainnet\.blockfrost\.io\b",
    "cardano_preprod": r"\bcardano-preprod\.blockfrost\.io\b",
    "cardano_preview": r"\bcardano-preview\.blockfrost\.io\b",
    "other_blockfrost_chain": r"\bmidnight-[a-z0-9-]+\.blockfrost\.io\b",
    "provider_sdk_or_config": r"@blockfrost/blockfrost-js|\b(?:BlockFrostAPI|BlockFrostApi|BLOCKFROST_[A-Z0-9_]+)\b",
    "auth_header_review": r"\bproject_id\b",
    "chain_write_or_evaluation": r"/tx/(?:submit|evaluate)\b|\btxSubmit\s*\(",
    "ipfs_review": r"\bipfs\.blockfrost\.io\b|/ipfs/(?:add|pin|gateway)\b|\bipfs(?:Add|PinAdd|Gateway)\s*\(",
    "possible_webhook_review": r"\bblockfrost\b[^\r\n]{0,140}\bwebhooks?\b|\bwebhooks?\b[^\r\n]{0,140}\bblockfrost\b|\bBLOCKFROST_[A-Z0-9_]*WEBHOOK[A-Z0-9_]*\b",
}
PATTERNS = {key: re.compile(value, re.IGNORECASE) for key, value in RULES.items()}
PROVIDER = {"cardano_mainnet", "cardano_preprod", "cardano_preview",
            "other_blockfrost_chain", "provider_sdk_or_config", "possible_webhook_review"}
SCOPE = "Literal triage only. No HTTP calls, compatibility checks or readiness verdict."


def inventory(root, show_paths=False):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("choose a normal source directory")
    stats, findings = Counter(), []
    total = 0
    pending = [(root, 0)]
    while pending:
        folder, depth = pending.pop()
        children = []
        for path in folder.iterdir():
            stats["entries"] += 1
            if stats["entries"] > MAX_ENTRIES:
                break
            if path.name.startswith(".") or path.name in SKIP:
                stats["excluded"] += 1
            elif path.is_symlink():
                stats["symlinks_skipped"] += 1
            else:
                children.append(path)
        if stats["entries"] > MAX_ENTRIES:
            stats["discovery_limit"] += 1
            break
        for path in sorted(children, key=lambda item: item.name):
            if path.is_dir():
                if depth < MAX_DEPTH:
                    pending.append((path, depth + 1))
                else:
                    stats["depth_limit"] += 1
                continue
            if path.suffix.lower() not in EXTENSIONS or not path.is_file():
                continue
            if stats["files_considered"] >= MAX_FILES or total >= MAX_TOTAL:
                stats["scan_limit"] += 1
                break
            stats["files_considered"] += 1
            try:
                limit = min(MAX_FILE, MAX_TOTAL - total)
                with path.open("rb") as file:
                    raw = file.read(limit + 1)
                total += len(raw)
                if len(raw) > limit:
                    stats["oversized"] += 1
                    continue
                data = raw.decode("utf-8-sig")
                if "\0" in data:
                    raise ValueError("binary")
            except (OSError, ValueError):
                stats["unreadable"] += 1
                continue
            stats["files_scanned"] += 1
            number = stats["files_scanned"]
            lines = []
            has_provider = False
            for line_no, line in enumerate(data.splitlines(), 1):
                keys = [key for key, pattern in PATTERNS.items() if pattern.search(line)]
                if keys:
                    lines.append((line_no, keys))
                if PROVIDER.intersection(keys) or "ipfs.blockfrost.io" in line.lower():
                    has_provider = True
            if not has_provider:
                continue
            for line_no, keys in lines:
                if len(findings) >= MAX_FINDINGS:
                    stats["findings_limit"] += 1
                    break
                record = {"file": number, "line": line_no, "checks": keys}
                if show_paths:
                    record["path"] = path.relative_to(root).as_posix()
                findings.append(record)
            if stats["findings_limit"]:
                break
        if stats["scan_limit"] or stats["findings_limit"]:
            break
    uncertainty = {"symlinks_skipped", "discovery_limit", "depth_limit", "scan_limit",
                   "findings_limit", "unreadable", "oversized"}
    partial = any(stats[key] for key in uncertainty)
    return {"scope": SCOPE, "partial": partial, "counts": dict(sorted(stats.items())),
            "checks": dict(sorted(Counter(key for r in findings for key in r["checks"]).items())),
            "findings": findings}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--show-paths", action="store_true", help="include private relative paths")
    args = parser.parse_args(argv)
    try:
        report = inventory(args.source, args.show_paths)
    except (OSError, ValueError):
        print("Cannot scan this directory.", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 1 if report["partial"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
