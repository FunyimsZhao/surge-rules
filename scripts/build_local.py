#!/usr/bin/env python3
"""Export a separate, self-contained rule snapshot for testing on this Mac."""
import argparse
import re
from pathlib import Path

from rule_utils import BASE, ROOT

# Preserve the original menu names for people who prefer the Chinese snapshot.
ZH_LABELS = {
    "Default Proxy": "默认代理",
    "AI (CN)": "国内 AI",
    "AI (Global)": "海外 AI",
    "Video (CN)": "国内视频",
    "Video (Global)": "海外视频",
    "Shopping (CN)": "国内购物",
    "Shopping (Global)": "海外购物",
    "Gaming (CN)": "国内游戏",
    "Gaming (Global)": "海外游戏",
    "Bilibili (CN)": "哔哩哔哩大陆",
    "Dev Tools (Global)": "海外开发",
    "Apple (CN)": "Apple 中国",
    "Apple (Global)": "Apple 全球",
    "Microsoft (CN)": "微软中国",
    "Microsoft (Global)": "微软全球",
    "Social (Global)": "海外社交",
    "General": "常用",
    "AI Providers": "AI 厂商",
    "Media": "影音",
    "Dev & Platforms": "开发与系统",
    "Social & Payments": "社交支付",
}


def chinese_labels(template):
    # Translate whole group names, menu categories and references only. Do this
    # before embedding local paths and lists so their contents stay untouched.
    labels = "|".join(map(re.escape, ZH_LABELS))
    pattern = rf"(^|, ?|include-other-group=|category=|「)({labels})(?= = select,|,|」|$)"
    return re.sub(pattern, lambda m: m[1] + ZH_LABELS[m[2]], template, flags=re.MULTILINE)


def inline_body(path):
    # External lists must not become profile sections or include directives.
    text = path.read_text(encoding="utf-8-sig")
    if re.search(r"(?m)^\s*(?:\[|#!)", text):
        raise ValueError(f"规则集含配置段或指令 {path.name}")
    return text.strip()


def local_profile(lang="en"):
    text = (ROOT / "Surge.conf").read_text(encoding="utf-8")
    if lang == "zh":
        text = chinese_labels(text)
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
    parser.add_argument("--lang", choices=("en", "zh"), default="en", help="策略组和菜单语言，默认英文")
    parser.add_argument("output", nargs="?", type=Path)
    args = parser.parse_args()
    filename = "Surge-Preview-ZH.local.conf" if args.lang == "zh" else "Surge-Preview.local.conf"
    output = args.output or ROOT / filename
    if not output.name.endswith(".local.conf"):
        parser.error("请使用 *.local.conf 文件名，避免误提交")
    content = local_profile(args.lang)
    try:
        with output.open("x", encoding="utf-8") as f:
            f.write(content)
    except FileExistsError:
        parser.error("已存在同名配置，请指定新的 *.local.conf 文件名")
    print(output)
