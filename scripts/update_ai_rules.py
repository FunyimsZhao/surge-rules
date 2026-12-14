#!/usr/bin/env python3
"""Rebuild the legacy AI domain list, optionally refreshing ChatGPT Voice IPs."""
import argparse
import json
from datetime import datetime
from ipaddress import ip_network
from pathlib import Path

from rule_utils import RULES, check_ip_change, is_public_network, read_source, save_or_check
from update_domains import legacy_domains

VOICE_URL = "https://openai.com/chatgpt-voice.json"
VOICE_PATH = RULES / "ip/openai-voice.list"
MAX_BYTES = 16 * 1024 * 1024
# The feed currently contains individual hosts. Review larger allocations manually.
MIN_PREFIX = {4: 24, 6: 48}


def voice_rules(data):
    if (not isinstance(data, dict) or not isinstance(data.get("creationTime"), str)
            or not isinstance(data.get("prefixes"), list)):
        raise ValueError("语音 IP 清单格式异常")
    published = datetime.fromisoformat(data["creationTime"].replace("Z", "+00:00"))
    if not published.tzinfo:
        raise ValueError("语音 IP 清单缺少时区")
    networks = set()
    for record in data["prefixes"]:
        if not isinstance(record, dict) or len(record) != 1:
            raise ValueError("语音 IP 清单格式异常")
        key, prefix = next(iter(record.items()))
        if not isinstance(prefix, str) or not prefix.partition("/")[2].isdigit() or "%" in prefix:
            raise ValueError("语音 IP 清单含无效 CIDR")
        net = ip_network(prefix)
        if (key != f"ipv{net.version}Prefix" or not is_public_network(net)
                or net.prefixlen < MIN_PREFIX[net.version]):
            raise ValueError(f"语音 IP 地址段无效 {prefix}")
        networks.add(net)
    if not networks:
        raise ValueError("语音 IP 清单为空")
    lines = [
        "# ChatGPT Voice 服务端目标地址，仅由 scripts/update_ai_rules.py 生成。",
        f"# {VOICE_URL} · 官方清单时间 {published.isoformat()}",
    ]
    previous = None
    for net in sorted(networks, key=lambda n: (n.version, int(n.network_address), n.prefixlen)):
        if previous and previous.version == net.version and previous.overlaps(net):
            raise ValueError(f"语音 IP 地址段重叠 {previous} 和 {net}")
        previous = net
        kind = "IP-CIDR" if net.version == 4 else "IP-CIDR6"
        lines.append(f"{kind},{net},no-resolve")
    return "\n".join(lines) + "\n"


def check_change(previous, current):
    def timestamp(text):
        return datetime.fromisoformat(text.splitlines()[1].split()[-1])

    if timestamp(current) < timestamp(previous):
        raise ValueError("语音清单时间倒退，保留现有列表")
    check_ip_change(previous, current)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--refresh-voice", action="store_true", help="从 OpenAI 更新语音 IP")
    inputs.add_argument("--voice-json", type=Path, help="使用已下载的官方语音 JSON")
    parser.add_argument("--check", action="store_true", help="仅比对生成结果，不写文件")
    args = parser.parse_args()
    outputs = {RULES / "domains/ai-global.list": legacy_domains()}
    if args.refresh_voice or args.voice_json:
        raw = read_source(VOICE_URL, args.voice_json, MAX_BYTES)
        result = voice_rules(json.loads(raw))
        if VOICE_PATH.is_file():
            check_change(VOICE_PATH.read_text(encoding="utf-8"), result)
        outputs[VOICE_PATH] = result
    for path, result in outputs.items():
        save_or_check(path, result, args.check)
        print(f"{path.name} OK")


if __name__ == "__main__":
    main()
