#!/usr/bin/env python3
"""Export a separate, self-contained rule snapshot for testing on this Mac."""
import argparse
import re
from pathlib import Path

from rule_utils import BASE, ROOT, read_rule_list, ruleset_reference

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
    "Apple Intelligence": "Apple 智能",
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


def resource_path(url, pattern):
    if not url.startswith(BASE) or not re.fullmatch(pattern, url[len(BASE):]):
        raise ValueError("预览只接受本仓库的公开规则和图标地址")
    path = ROOT / url[len(BASE):]
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"资源不存在或是符号链接 {path.name}")
    return path


def inline_body(path):
    return read_rule_list(path, domains_only=path.parent.name in ("ai", "domains"))


def local_profile(lang="en"):
    text = (ROOT / "Surge.conf").read_text(encoding="utf-8-sig")
    if lang == "zh":
        text = chinese_labels(text)
    return embed_resources(text)


def embed_resources(text):
    sets = {}
    lines = []
    section = None

    def local_icon(match):
        path = resource_path(match[2], r"icons/[a-z0-9-]+\.png")
        return match[1] + path.as_uri()

    for number, line in enumerate(text.splitlines(keepends=True), 1):
        # Only rewrite complete resource fields. Ignore example URLs in comments.
        entry = line.strip()
        if entry.startswith("#!"):
            raise ValueError(f"主配置第 {number} 行含外部指令")
        if not entry or entry.startswith(("#", ";", "//")):
            lines.append(line)
            continue
        if entry.startswith("["):
            section = entry.lower()
        elif section == "[proxy]" or re.search(r"(?i),\s*policy-path\s*=", entry):
            raise ValueError(f"主配置第 {number} 行含节点或订阅，请使用公开模板")
        url = ruleset_reference(entry)
        if url is None:
            if re.search(r"(?i)\b(?:RULE|DOMAIN)-SET\s*,", entry):
                raise ValueError(f"主配置第 {number} 行含无法内嵌的规则集")
            line = re.sub(r"(?i)(,\s*icon-url\s*=\s*)([^,\s]+)", local_icon, line)
        elif url != "LAN":
            path = resource_path(url, r"rules/[a-z]+/[a-z0-9-]+\.list")
            name = path.parent.name + "-" + path.stem
            if name not in sets:
                sets[name] = f"[Ruleset {name}]\n" + inline_body(path)
            line = line.replace(url, name, 1)
        lines.append(line)

    if not sets:
        raise ValueError("存在无法内嵌的资源，请核对主配置")
    return ("# 本机预览。规则为生成时的快照，图标引用本机仓库。\n" + "".join(lines)
            + "\n" + "\n\n".join(sets.values()) + "\n")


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
