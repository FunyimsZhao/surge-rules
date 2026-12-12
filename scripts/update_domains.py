#!/usr/bin/env python3
"""Rebuild the two combined domain lists still used by older profiles."""
import argparse
import re

from rule_utils import BASE, ROOT, RULES, save_or_check

GLOBAL_SOURCES = ("services/github.list", "domains/dev-global.list", "services/google.list",
                  "domains/social-global.list", "domains/other-global.list")


def combine(title, sources):
    chunks = []
    for name in sources:
        path = RULES / name
        if path.resolve() != path:
            raise ValueError(f"不接受重定向的规则路径 {name}")
        body = path.read_text(encoding="utf-8").strip()
        if not any(line.startswith("DOMAIN") for line in body.splitlines()):
            raise ValueError(f"域名清单为空 {name}")
        chunks.append(body)
    if not chunks:
        raise ValueError(f"缺少{title}域名清单")
    return (f"# 旧版「{title}」合并域名表。由 python3 scripts/update_domains.py 生成。\n\n"
            + "\n\n".join(chunks) + "\n")


def public_providers(profile):
    # Only allow named public lists. A glob would also publish ignored *.local.list files.
    return sorted(re.findall(r"^RULE-SET," + re.escape(BASE) + r"rules/(ai/[a-z0-9-]+\.list),",
                             profile, re.MULTILINE))


def legacy_domains():
    profile = (ROOT / "Surge.conf").read_text(encoding="utf-8")
    return combine("海外 AI", public_providers(profile))


def combined_lists():
    return {RULES / "domains/ai-global.list": legacy_domains(),
            RULES / "domains/global.list": combine("海外通用", GLOBAL_SOURCES)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="仅比对生成结果，不写文件")
    args = parser.parse_args()
    for path, content in combined_lists().items():
        save_or_check(path, content, args.check)
        print(f"{path.name} OK")
