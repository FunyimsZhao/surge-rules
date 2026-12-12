#!/usr/bin/env python3
"""Export a separate, self-contained rule snapshot for testing on this Mac."""
import argparse
import re
from pathlib import Path

from rule_utils import BASE, ROOT


def inline_body(path):
    # External lists must not become profile sections or include directives.
    text = path.read_text(encoding="utf-8-sig")
    if re.search(r"(?m)^\s*(?:\[|#!)", text):
        raise ValueError(f"规则集含配置段或指令 {path.name}")
    return text.strip()


def local_profile():
    text = (ROOT / "Surge.conf").read_text(encoding="utf-8")
    sets = []

    def embed(match):
        relative = match[1]
        path = ROOT / relative
        if path.resolve() != path:
            raise ValueError(f"不接受符号链接 {relative}")
        if relative.startswith("icons/"):
            if not path.is_file():
                raise ValueError(f"缺少 {relative}")
            return path.as_uri()
        name = path.parent.name + "-" + path.stem
        sets.append(f"[Ruleset {name}]\n" + inline_body(path))
        return name

    template = re.sub(re.escape(BASE) + r"(rules/[a-z]+/[a-z0-9-]+\.list|icons/[a-z0-9-]+\.png)",
                      embed, text)
    if BASE in template or not sets:
        raise ValueError("存在无法内嵌的资源，请核对主配置")
    return ("# 本机预览。规则为生成时的快照，图标引用本机仓库。\n" + template
            + "\n" + "\n\n".join(sets) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=ROOT / "Surge-Preview.local.conf")
    output = parser.parse_args().output
    if not output.name.endswith(".local.conf"):
        parser.error("请使用 *.local.conf 文件名，避免误提交")
    content = local_profile()
    try:
        with output.open("x", encoding="utf-8") as f:
            f.write(content)
    except FileExistsError:
        parser.error("已存在同名配置，请指定新的 *.local.conf 文件名")
    print(output)
