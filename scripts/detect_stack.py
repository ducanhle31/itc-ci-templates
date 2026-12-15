#!/usr/bin/env python3
"""Job 0: Nhận diện danh sách tệp thay đổi (diff) và công nghệ áp dụng cho Lớp B."""
import base64
import json
import os
import subprocess
from pathlib import Path


def get_changed_files() -> list[str]:
    event_name = os.environ.get("EVENT_NAME", "")
    base_ref = os.environ.get("BASE_REF", "")
    before_sha = os.environ.get("BEFORE_SHA", "")

    if event_name == "pull_request" and base_ref:
        cmd = ["git", "diff", "--name-only", "--diff-filter=ACMRT", f"origin/{base_ref}...HEAD"]
    elif before_sha and before_sha != "0" * 40:
        cmd = ["git", "diff", "--name-only", "--diff-filter=ACMRT", f"{before_sha}..HEAD"]
    else:
        cmd = ["git", "diff", "--name-only", "--diff-filter=ACMRT", "HEAD~1..HEAD"]

    try:
        out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
        return [line.strip() for line in out.splitlines() if line.strip() and not line.startswith(".itc-ci-tools/")]
    except subprocess.CalledProcessError:
        return []


def has_nextjs_project() -> bool:
    pkg = Path("package.json")
    if not pkg.exists():
        return False
    try:
        data = json.loads(pkg.read_text(encoding="utf-8"))
        deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
        return "next" in deps or "react" in deps
    except Exception:
        return False


def main():
    files = get_changed_files()
    has_odoo = any(
        f.endswith(".py")
        or f.endswith("ir.model.access.csv")
        or f.endswith("__manifest__.py")
        or (f.endswith(".xml") and any((Path(f).parent.parents[i] / "__manifest__.py").exists() for i in range(min(3, len(Path(f).parent.parents)))))
        for f in files
    )
    has_nextjs = has_nextjs_project() and any(
        f.endswith((".js", ".jsx", ".ts", ".tsx")) or Path(f).name == "package.json"
        for f in files
    )
    has_config = any(
        Path(f).name.startswith("Dockerfile")
        or f.endswith((".yml", ".yaml", ".json"))
        for f in files
    )

    encoded = base64.b64encode("\n".join(files).encode("utf-8")).decode("ascii")
    gh_output = os.environ.get("GITHUB_OUTPUT")
    outputs = {
        "has_odoo": str(has_odoo).lower(),
        "has_nextjs": str(has_nextjs).lower(),
        "has_config": str(has_config).lower(),
        "changed_files_b64": encoded,
    }
    if gh_output:
        with open(gh_output, "a", encoding="utf-8") as fh:
            for k, v in outputs.items():
                fh.write(f"{k}={v}\n")
    else:
        print(json.dumps({"changed_count": len(files), **outputs}, indent=2))


if __name__ == "__main__":
    main()
