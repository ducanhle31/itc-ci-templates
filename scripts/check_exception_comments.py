#!/usr/bin/env python3
"""Lớp A4: Kiểm tra cú pháp chuẩn của comment security-reviewed và security-gap (Mục 2.4.3 & 2.5)."""
import base64
import os
import re
import sys

REVIEWED_RE = re.compile(
    r"security-reviewed: rule=([A-Z0-9-]+(?:,[A-Z0-9-]+)*) \| risk=(LOW|MEDIUM|HIGH) \| by=([^|]+) \| pr=#(\d+)"
)
GAP_RE = re.compile(
    r"security-gap: pattern=([a-z0-9-]+) \| risk=(LOW|MEDIUM|HIGH) \| by=([^|]+) \| pr=#(\d+)"
)


def check_file(filepath: str) -> list[tuple[str, int, str, str]]:
    errors = []
    try:
        lines = open(filepath, encoding="utf-8", errors="ignore").read().splitlines()
    except OSError:
        return errors

    for idx, line in enumerate(lines):
        lineno = idx + 1
        if "security-reviewed:" in line:
            m = REVIEWED_RE.search(line)
            if not m:
                errors.append((
                    filepath, lineno, "EX-SYNTAX",
                    "Sai cu phap security-reviewed. Chuan: security-reviewed: rule=MA1,MA2 | risk=HIGH|MEDIUM|LOW | by=<nguoi duyet> | pr=#<so>"
                ))
                continue
            rules = m.group(1).split(",")
            if "KEY-01" in rules:
                errors.append((
                    filepath, lineno, "KEY-01",
                    "Tuyet doi khong cho phep ngoai le bang comment doi voi KEY-01 (bi mat that bi lo)."
                ))
            next_block = "\n".join(lines[idx + 1 : idx + 4])
            if "Lý do:" not in next_block and "Ly do:" not in next_block:
                errors.append((filepath, lineno, "EX-REASON", "Thieu dong 'Lý do:' ngay duoi comment security-reviewed."))
            if "Kiểm soát bù:" not in next_block and "Kiem soat bu:" not in next_block:
                errors.append((filepath, lineno, "EX-COMP", "Thieu dong 'Kiểm soát bù:' ngay duoi comment security-reviewed."))

        elif "security-gap:" in line:
            m = GAP_RE.search(line)
            if not m:
                errors.append((
                    filepath, lineno, "GAP-SYNTAX",
                    "Sai cu phap security-gap. Chuan: security-gap: pattern=ten-loi | risk=HIGH|MEDIUM|LOW | by=<nguoi phat hien> | pr=#<so>"
                ))
                continue
            risk = m.group(2)
            next_block = "\n".join(lines[idx + 1 : idx + 4])
            if "Mô tả:" not in next_block and "Mo ta:" not in next_block:
                errors.append((filepath, lineno, "GAP-DESC", "Thieu dong 'Mô tả:' ngay duoi comment security-gap."))
            if risk == "HIGH" and ("Xử lý tạm:" not in next_block and "Xu ly tam:" not in next_block):
                errors.append((filepath, lineno, "GAP-MITIGATE", "security-gap muc HIGH bat buoc phai co dong 'Xử lý tạm:'."))

    return errors


def main():
    raw_b64 = os.environ.get("CHANGED_FILES_B64", "")
    files = base64.b64decode(raw_b64).decode("utf-8").splitlines() if raw_b64 else []
    target_exts = (".py", ".xml", ".js", ".ts", ".tsx", ".jsx")

    all_errors = []
    for f in files:
        if f.endswith(target_exts) and os.path.exists(f):
            all_errors.extend(check_file(f))

    for f, line, code, msg in all_errors:
        print(f"::error file={f},line={line},title=[{code}]::{msg}")

    if all_errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
