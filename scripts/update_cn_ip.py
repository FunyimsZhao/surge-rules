#!/usr/bin/env python3
"""Generate the repository's mainland China IP rule set from APNIC statistics."""

import argparse
from datetime import datetime
from ipaddress import (
    IPv4Address, IPv6Network, collapse_addresses, summarize_address_range,
)
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen


SOURCE = "https://ftp.apnic.net/stats/apnic/delegated-apnic-latest"
OUTPUT = Path(__file__).resolve().parents[1] / "rules/ip/cn.list"
MAX_BYTES = 32 * 1024 * 1024
MIN_PREFIX = {"ipv4": 8, "ipv6": 16}


def generate(data):
    records = (line.split("|") for line in data.splitlines()
               if line.strip() and not line.startswith("#"))
    header = next(records, [])
    if len(header) != 7 or header[:2] != ["2", "apnic"] or not header[2].isdigit():
        raise ValueError("输入缺少有效的 APNIC v2 报告头")
    report_date = datetime.strptime(header[5], "%Y%m%d").date()

    networks = {"ipv4": [], "ipv6": []}
    count = 0
    for fields in records:
        if len(fields) == 6 and fields[-1] == "summary":
            continue
        if len(fields) < 7 or fields[0] != "apnic":
            raise ValueError("报告中的分配记录格式错误")
        count += 1
        _, country, family, start, amount, _, status = fields[:7]
        if country != "CN" or status not in {"allocated", "assigned"}:
            continue
        if family == "ipv4":
            first = IPv4Address(start)
            last = first + (int(amount) - 1)
            networks[family].extend(summarize_address_range(first, last))
        elif family == "ipv6":
            networks[family].append(IPv6Network((start, int(amount))))

    if count != int(header[3]) or not all(networks.values()):
        raise ValueError("报告不完整，保留现有列表")
    lines = [
        "# 中国大陆 IP，来自 APNIC 的公开分配统计（地区代码 CN）。",
        f"# 数据截至 {report_date}，报告编号 {header[2]}。",
        "# 仅用于按分配地分流。地址实际使用地可能不同。",
        "# APNIC 不保证统计准确性，也不对使用数据引起的损失负责。",
        "# 此文件由 scripts/update_cn_ip.py 生成。手工例外请写入单独的规则集。",
    ]
    for family, rule in (("ipv4", "IP-CIDR"), ("ipv6", "IP-CIDR6")):
        min_prefix = MIN_PREFIX[family]
        for network in collapse_addresses(networks[family]):
            if (not network.is_global or network.is_multicast
                    or network.is_private or network.is_loopback
                    or network.is_link_local or network.is_reserved
                    or network.prefixlen < min_prefix):
                raise ValueError(f"报告出现特殊用途或异常超大地址段 {network}，请核查")
            lines.append(f"{rule},{network}")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="使用已下载的 APNIC 未压缩报告")
    parser.add_argument("--check", action="store_true", help="仅比对生成结果，不写文件")
    args = parser.parse_args()
    if args.input:
        data = args.input.read_bytes()
    else:
        with urlopen(SOURCE, timeout=60) as response:
            data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("APNIC 报告体积超出预期上限")

    result = generate(data.decode("ascii"))
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != result:
            raise SystemExit(f"需更新 {OUTPUT.name}")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=OUTPUT.parent, mode="w", encoding="utf-8",
                                delete=False) as staged:
            staged.write(result)
        stage = Path(staged.name)
        stage.chmod(0o644)
        stage.replace(OUTPUT)
    print(f"{OUTPUT}: {result.count('IP-CIDR,')} IPv4, {result.count('IP-CIDR6,')} IPv6")


if __name__ == "__main__":
    main()
