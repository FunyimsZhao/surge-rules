#!/usr/bin/env python3
"""Generate the repository's mainland China IP rule set from APNIC statistics."""

import argparse
import re
from collections import Counter
from datetime import datetime
from ipaddress import (
    IPv4Address, IPv6Network, collapse_addresses, summarize_address_range,
)
from pathlib import Path

from rule_utils import RULES, check_ip_change, is_public_network, read_source, save_or_check

SOURCE = "https://ftp.apnic.net/stats/apnic/delegated-apnic-latest"
OUTPUT = RULES / "ip/cn.list"
MAX_BYTES = 32 * 1024 * 1024
MIN_PREFIX = {"ipv4": 8, "ipv6": 16}


def generate(data):
    records = (line.split("|") for line in data.splitlines()
               if line.strip() and not line.startswith("#"))
    header = next(records, [])
    if (len(header) != 7 or header[:2] != ["2", "apnic"]
            or not header[3].isdigit()
            or not all(re.fullmatch(r"[0-9]{8}", header[i]) for i in (2, 4, 5))):
        raise ValueError("输入缺少有效的 APNIC v2 报告头")
    report_date = datetime.strptime(header[5], "%Y%m%d").date()

    networks = {"ipv4": [], "ipv6": []}
    expected, counts = {}, Counter()
    for fields in records:
        if len(fields) == 6 and fields[-1] == "summary":
            registry, country, family, start, amount, _ = fields
            if ((registry, country, start) != ("apnic", "*", "*")
                    or family in expected or not amount.isdigit()):
                raise ValueError("报告汇总记录格式错误")
            expected[family] = int(amount)
            continue
        if len(fields) != 7 or fields[0] != "apnic":
            raise ValueError("报告中的分配记录格式错误")
        _, country, family, start, amount, _, status = fields
        counts[family] += 1
        if country != "CN" or family == "asn":
            continue
        if status in {"available", "reserved"}:
            continue
        if status not in {"allocated", "assigned"}:
            raise ValueError("未知的 CN 地址分配状态，保留现有列表")
        if not amount.isdigit() or int(amount) < 1:
            raise ValueError("分配数量或前缀长度无效")
        if family == "ipv4":
            first = IPv4Address(start)
            last = first + (int(amount) - 1)
            networks[family].extend(summarize_address_range(first, last))
        elif family == "ipv6":
            if "%" in start:
                raise ValueError("APNIC IPv6 分配记录不能含接口标识")
            networks[family].append(IPv6Network((start, int(amount))))

    if (set(expected) != {"asn", "ipv4", "ipv6"} or dict(counts) != expected
            or sum(counts.values()) != int(header[3]) or not all(networks.values())):
        raise ValueError("报告总数或分类型计数不符，保留现有列表")
    lines = [
        "# 中国大陆 IP，来自 APNIC 的公开分配统计（地区代码 CN）。",
        f"# 数据截至 {report_date}，报告编号 {header[2]}。",
        "# 仅用于按分配地分流。地址实际使用地可能不同。",
        "# APNIC 不保证统计准确性，也不对使用数据引起的损失负责。",
        "# 此文件由 scripts/update_cn_ip.py 生成。手工例外请写入单独的规则集。",
    ]
    for family, rule in (("ipv4", "IP-CIDR"), ("ipv6", "IP-CIDR6")):
        min_prefix = MIN_PREFIX[family]
        # Merging adjacent allocations preserves the address total. An overlap
        # or duplicated allocation would otherwise disappear during collapse.
        remaining = sum(net.num_addresses for net in networks[family])
        for network in collapse_addresses(networks[family]):
            remaining -= network.num_addresses
            if not is_public_network(network) or network.prefixlen < min_prefix:
                raise ValueError(f"报告出现特殊用途或异常超大地址段 {network}，请核查")
            lines.append(f"{rule},{network}")
        if remaining:
            raise ValueError(f"APNIC 的 CN {family} 分配记录存在重叠，请核查")
    return "\n".join(lines) + "\n"


def check_change(previous, current):
    def version(text):
        match = re.search(r"数据截至 ([0-9-]+)，报告编号 ([0-9]+)", text)
        if not match:
            raise ValueError("无法确认 APNIC 报告版本")
        return match.groups()

    if any(new < old for new, old in zip(version(current), version(previous))):
        raise ValueError("APNIC 数据日期或报告编号倒退，保留现有列表")
    check_ip_change(previous, current)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="使用已下载的 APNIC 未压缩报告")
    parser.add_argument("--check", action="store_true", help="仅比对生成结果，不写文件")
    args = parser.parse_args()
    data = read_source(SOURCE, args.input, MAX_BYTES)
    result = generate(data.decode("ascii"))
    if OUTPUT.is_file():
        check_change(OUTPUT.read_text(encoding="utf-8"), result)
    save_or_check(OUTPUT, result, args.check)
    print(f"{OUTPUT}: {result.count('IP-CIDR,')} IPv4, {result.count('IP-CIDR6,')} IPv6")


if __name__ == "__main__":
    main()
