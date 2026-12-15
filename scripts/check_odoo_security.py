#!/usr/bin/env python3
"""Lớp B1: Kiểm tra quy tắc an toàn Odoo (ACL CSV, XML/QWeb, requirements.txt) & lọc ngoại lệ Semgrep."""
import argparse
import base64
import csv
import json
import os
import re
import sys
import xml.etree.ElementTree as ET


def has_valid_exception(filepath: str, lineno: int, rule_id: str) -> bool:
    """Kiểm tra trong 5 dòng phía trên có comment security-reviewed hợp lệ cho rule_id không."""
    if rule_id == "KEY-01":
        return False
    try:
        lines = open(filepath, encoding="utf-8", errors="ignore").read().splitlines()
    except OSError:
        return False
    start = max(0, lineno - 6)
    window = "\n".join(lines[start:lineno])
    m = re.search(r"security-reviewed: rule=([A-Z0-9-]+(?:,[A-Z0-9-]+)*)", window)
    if not m:
        return False
    base_rule = rule_id.replace("-PY", "")
    rules = m.group(1).split(",")
    return rule_id in rules or base_rule in rules


def check_acl_csv(filepath: str) -> list[tuple[str, int, str, str, str]]:
    findings = []
    with open(filepath, encoding="utf-8", errors="ignore", newline="") as fh:
        raw_lines = fh.read().splitlines()
    for idx, raw in enumerate(raw_lines, start=1):
        if raw.strip().startswith("#"):
            findings.append((filepath, idx, "error", "ACL-CSV", "File CSV khong duoc chua dong # comment (Odoo se loi khi cai/nang cap). Hay chuyen ngoai le sang XML."))
    reader = csv.reader(raw_lines)
    header = next(reader, None)
    if not header or len(header) < 8:
        findings.append((filepath, 1, "error", "ACL-CSV", "File ir.model.access.csv khong du 8 cot chuan Odoo."))
        return findings
    for idx, row in enumerate(reader, start=2):
        if not row or all(not c.strip() for c in row):
            continue
        if len(row) < 8:
            findings.append((filepath, idx, "error", "ACL-CSV", f"Dong ACL thieu cot ({len(row)}/8)."))
            continue
        group_id = row[3].strip()
        if not group_id:
            findings.append((filepath, idx, "error", "ACL-01", "Dong ACL de trong group_id:id. Neu can ngoai le, khai bao bang XML kem comment security-reviewed."))
        elif group_id in ("base.group_portal", "base.group_public"):
            findings.append((filepath, idx, "warning", "ACL-03", f"Cap quyen ACL cho {group_id} — Dev Lead xac nhan co chu dich va co record rule di kem."))
    return findings


def check_xml_file(filepath: str) -> list[tuple[str, int, str, str, str]]:
    findings = []
    content = open(filepath, encoding="utf-8", errors="ignore").read()
    lines = content.splitlines()
    try:
        ET.fromstring(content)
    except ET.ParseError as exc:
        line = exc.position[0] if exc.position else 1
        findings.append((filepath, line, "error", "XML-SYNTAX", f"Loi cu phap XML: {exc}"))
        return findings

    for idx, line in enumerate(lines, start=1):
        if "t-raw=" in line:
            lvl = "warning" if has_valid_exception(filepath, idx, "EXP-04") else "error"
            findings.append((filepath, idx, lvl, "EXP-04", "Cam dung t-raw trong template QWeb (nguy co XSS)."))
        if "implied_ids" in line and ("base.group_system" in line or "base.group_erp_manager" in line):
            lvl = "warning" if has_valid_exception(filepath, idx, "GRP-01") else "error"
            findings.append((filepath, idx, lvl, "GRP-01", "Nhom XML khong duoc implied_ids toi base.group_system hoac base.group_erp_manager."))
        if "[(1, '=', 1)]" in line or '[(1, "=", 1)]' in line:
            findings.append((filepath, idx, "warning", "RULE-02", "Phat hien domain_force luon dung [(1, '=', 1)] — kiem tra khong viet rule toan cuc rong."))
    return findings


def check_requirements(filepath: str) -> list[tuple[str, int, str, str, str]]:
    findings = []
    for idx, line in enumerate(open(filepath, encoding="utf-8", errors="ignore").read().splitlines(), start=1):
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("-"):
            continue
        if "==" not in s:
            findings.append((filepath, idx, "warning", "3P-02", f"Thu vien '{s}' chua ghim phien ban co dinh (==)."))
    return findings


def process_semgrep_json(json_path: str, mode: str):
    if not os.path.exists(json_path):
        return
    data = json.loads(open(json_path, encoding="utf-8").read())
    has_blocking = False
    for res in data.get("results", []):
        rule_id = res.get("check_id", "").split(".")[-1]
        filepath = res.get("path", "")
        line = res.get("start", {}).get("line", 1)
        msg = res.get("extra", {}).get("message", "")
        sev = res.get("extra", {}).get("severity", "WARNING").upper()

        if sev == "ERROR":
            if has_valid_exception(filepath, line, rule_id):
                print(f"::warning file={filepath},line={line},title=[{rule_id}-EX]::Co ngoai le security-reviewed hop le — Dev Lead duyet tren PR. {msg}")
            elif mode == "warn":
                print(f"::warning file={filepath},line={line},title=[{rule_id}]::{msg}")
            else:
                print(f"::error file={filepath},line={line},title=[{rule_id}]::{msg}")
                has_blocking = True
        else:
            print(f"::warning file={filepath},line={line},title=[{rule_id}]::{msg}")

    if has_blocking:
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--semgrep-json", default="")
    args = parser.parse_args()
    mode = os.environ.get("CI_MODE", "enforce")

    if args.semgrep_json:
        process_semgrep_json(args.semgrep_json, mode)
        return

    raw_b64 = os.environ.get("CHANGED_FILES_B64", "")
    files = base64.b64decode(raw_b64).decode("utf-8").splitlines() if raw_b64 else []
    all_findings = []
    for f in files:
        if not os.path.exists(f):
            continue
        if f.endswith("ir.model.access.csv"):
            all_findings.extend(check_acl_csv(f))
        elif f.endswith(".xml"):
            all_findings.extend(check_xml_file(f))
        elif os.path.basename(f) == "requirements.txt":
            all_findings.extend(check_requirements(f))

    has_blocking = False
    for f, line, lvl, code, msg in all_findings:
        out_lvl = "warning" if (mode == "warn" and lvl == "error") else lvl
        print(f"::{out_lvl} file={f},line={line},title=[{code}]::{msg}")
        if out_lvl == "error":
            has_blocking = True

    if has_blocking:
        sys.exit(1)


if __name__ == "__main__":
    main()
