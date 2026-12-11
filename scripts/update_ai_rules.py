#!/usr/bin/env python3
"""Rebuild the legacy domain list, optionally refreshing ChatGPT Voice IPs."""
import argparse
import json
from datetime import datetime
from ipaddress import ip_network
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1] / "rules"
VOICE_URL = "https://openai.com/chatgpt-voice.json"
USER_AGENT = "Mozilla/5.0 (compatible; surge-rules-updater/1.0)"
MAX_BYTES = 16 * 1024 * 1024
MIN_PREFIX = {4: 8, 6: 16}


def voice_rules(data):
    published = datetime.fromisoformat(data["creationTime"].replace("Z", "+00:00"))
    networks = set()
    for record in data["prefixes"]:
        if not isinstance(record, dict) or len(record) != 1:
            raise ValueError("语音 IP 清单格式异常")
        key, prefix = next(iter(record.items()))
        net = ip_network(prefix)
        if (key != f"ipv{net.version}Prefix" or not net.is_global or net.is_multicast
                or net.is_private or net.is_loopback or net.is_link_local
                or net.is_reserved or net.prefixlen < MIN_PREFIX[net.version]):
            raise ValueError(f"语音 IP 地址段无效 {prefix}")
        networks.add(net)
    if not networks:
        raise ValueError("语音 IP 清单为空")
    lines = [
        "# ChatGPT Voice 服务端目标地址，仅由 scripts/update_ai_rules.py 生成。",
        f"# {VOICE_URL} · 官方清单时间 {published.isoformat()}",
    ]
    for net in sorted(networks, key=lambda n: (n.version, int(n.network_address), n.prefixlen)):
        kind = "IP-CIDR" if net.version == 4 else "IP-CIDR6"
        lines.append(f"{kind},{net},no-resolve")
    return "\n".join(lines) + "\n"


def legacy_domains():
    providers = sorted((ROOT / "ai").glob("*.list"))
    if not providers:
        raise ValueError("缺少厂商域名清单")
    return ("# 旧版「海外 AI」合并域名表。请修改 rules/ai 下的厂商清单后运行\n"
            "# python3 scripts/update_ai_rules.py 重新生成。\n\n"
            + "\n\n".join(p.read_text(encoding="utf-8").strip() for p in providers) + "\n")


def write_atomic(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8",
                            delete=False) as staged:
        staged.write(content)
    stage = Path(staged.name)
    stage.chmod(0o644)
    stage.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--refresh-voice", action="store_true", help="从 OpenAI 更新语音 IP")
    inputs.add_argument("--voice-json", type=Path, help="使用已下载的官方语音 JSON")
    parser.add_argument("--check", action="store_true", help="仅比对生成结果，不写文件")
    args = parser.parse_args()
    outputs = {ROOT / "domains/ai-global.list": legacy_domains()}
    if args.refresh_voice or args.voice_json:
        if args.voice_json:
            data = json.loads(args.voice_json.read_bytes())
        else:
            req = Request(VOICE_URL, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urlopen(req, timeout=45) as response:
                raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("语音 IP 清单体积超出预期上限")
            data = json.loads(raw)
        outputs[ROOT / "ip/openai-voice.list"] = voice_rules(data)
    for path, result in outputs.items():
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != result:
                raise SystemExit(f"需更新 {path.name}")
        else:
            write_atomic(path, result)
        print(f"{path.name} OK")


if __name__ == "__main__":
    main()
