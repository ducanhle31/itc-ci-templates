#!/usr/bin/env python3
"""Lớp B3: Kiểm tra cú pháp Dockerfile (cấm :latest), YAML, JSON."""
import base64
import json
import os
import re
import sys
from pathlib import Path
import yaml


def main():
    raw_b64 = os.environ.get("CHANGED_FILES_B64", "")
    files = base64.b64decode(raw_b64).decode("utf-8").splitlines() if raw_b64 else []
    errors = []

    for f in files:
        if not f or not os.path.exists(f):
            continue
        name = Path(f).name
        if name.startswith("Dockerfile"):
            for idx, line in enumerate(open(f, encoding="utf-8", errors="ignore").read().splitlines(), start=1):
                if re.match(r"^\s*FROM\s+\S+:latest(\s|$)", line, re.IGNORECASE):
                    errors.append((f, idx, "CFG-DOCKER-LATEST", "Cam dung the ':latest' trong Dockerfile. Hay ghim phien ban image co dinh."))
        elif f.endswith((".yml", ".yaml")):
            try:
                list(yaml.safe_load_all(open(f, encoding="utf-8").read()))
            except yaml.YAMLError as exc:
                line = getattr(getattr(exc, "problem_mark", None), "line", 0) + 1
                errors.append((f, line, "CFG-YAML-SYNTAX", f"Loi cu phap YAML: {exc}"))
        elif f.endswith(".json"):
            try:
                json.loads(open(f, encoding="utf-8").read())
            except json.JSONDecodeError as exc:
                errors.append((f, exc.lineno, "CFG-JSON-SYNTAX", f"Loi cu phap JSON: {exc.msg}"))

    for f, line, code, msg in errors:
        print(f"::error file={f},line={line},title=[{code}]::{msg}")

    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
