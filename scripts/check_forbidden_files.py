#!/usr/bin/env python3
"""Lớp A2: Chặn tệp cấu hình nhạy cảm, tệp rác và tệp vượt ngưỡng dung lượng."""
import argparse
import base64
import fnmatch
import json
import os
import re
import sys
from pathlib import Path


def load_site_allowlist() -> list[str]:
    """Đọc tệp ngoại lệ riêng của từng site (.itc-ci-allowlist.yml) nếu có."""
    allow_file = Path(".itc-ci-allowlist.yml")
    if not allow_file.exists():
        return []
    patterns = []
    for line in allow_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("- "):
            val = line[2:].strip().strip('"').strip("'")
            if val:
                patterns.append(val)
    return patterns


def is_allowed(path: str, allowed_suffixes: list[str], site_allowlist: list[str]) -> bool:
    if any(path.endswith(s) for s in allowed_suffixes):
        return True
    return any(fnmatch.fnmatch(path, pat) for pat in site_allowlist)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    args = parser.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    mode = os.environ.get("CI_MODE", "enforce")
    max_mb = float(os.environ.get("MAX_FILE_SIZE_MB", cfg.get("max_file_size_mb", 5)))
    raw_b64 = os.environ.get("CHANGED_FILES_B64", "")
    files = base64.b64decode(raw_b64).decode("utf-8").splitlines() if raw_b64 else []

    compiled = [re.compile(p, re.IGNORECASE) for p in cfg.get("forbidden_patterns", [])]
    allowed_suffixes = cfg.get("allowed_template_suffixes", [".example", ".sample", ".template"])
    site_allowlist = load_site_allowlist()

    violations = []
    for f in files:
        if not f or not os.path.exists(f):
            continue
        if is_allowed(f, allowed_suffixes, site_allowlist):
            continue

        for pat in compiled:
            if pat.search(f):
                violations.append((f, "ORG-FORBIDDEN-FILE", f"Tep nhay cam hoac tep rac bi cam: {f}"))
                break

        size_mb = os.path.getsize(f) / (1024 * 1024)
        if size_mb > max_mb:
            violations.append((f, "ORG-FILE-SIZE", f"Tep vuot nguong dung luong ({size_mb:.2f}MB > {max_mb:.1f}MB): {f}"))

    level = "warning" if mode == "warn" else "error"
    for f, code, msg in violations:
        print(f"::{level} file={f},line=1,title=[{code}]::{msg}")

    if violations and mode != "warn":
        sys.exit(1)


if __name__ == "__main__":
    main()
