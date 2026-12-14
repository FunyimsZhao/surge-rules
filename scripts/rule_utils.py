"""Shared I/O and validation for the public Surge rule lists."""
import re
from collections import Counter
from ipaddress import ip_network
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "rules"
BASE = "https://raw.githubusercontent.com/FunyimsZhao/surge-rules/main/"


def ruleset_reference(line):
    kind, _, rest = line.partition(",")
    if kind.strip().upper() == "RULE-SET":
        return rest.partition(",")[0].strip()
    return None


def is_public_network(net):
    # ipaddress can mark the deprecated IPv6 site-local range as global.
    return (net.is_global and not net.is_multicast and not net.is_private
            and not net.is_loopback and not net.is_link_local and not net.is_reserved
            and not (net.version == 6 and net.is_site_local))


def rule_network(line):
    kind, prefix, *flags = line.split(",")
    network = ip_network(prefix)
    expected = "IP-CIDR" if network.version == 4 else "IP-CIDR6"
    if (kind != expected or not prefix.partition("/")[2].isdigit() or "%" in prefix
            or flags not in ([], ["no-resolve"])):
        raise ValueError("地址族或参数无效")
    return network


def check_ip_change(previous, current):
    # The same number of prefixes can cover vastly different address spaces.
    # Both generators emit disjoint CIDRs, so the address counts are additive.
    def totals(text):
        counts = Counter()
        for line in text.splitlines():
            if line.startswith(("IP-CIDR,", "IP-CIDR6,")):
                net = rule_network(line)
                counts["地址段总数"] += 1
                counts[f"IPv{net.version} 地址段数"] += 1
                counts[f"IPv{net.version} 覆盖地址数"] += net.num_addresses
        return counts

    old, new = totals(previous), totals(current)
    if not old:
        raise ValueError("现有列表缺少地址段，请人工复核")
    for metric, before in old.items():
        after = new[metric]
        if after * 2 < before or after > before * 2:
            raise ValueError(f"{metric}变化异常（{before} → {after}），请人工复核")


def read_rule_list(path, *, domains_only=False):
    """Accept only the repository's policy-free rules, even in local snapshots."""
    text = path.read_text(encoding="utf-8-sig")
    count = 0
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if line.startswith("#!"):
            raise ValueError(f"{path.name} 第 {number} 行含配置指令")
        if not line or line.startswith(("#", "//", ";")):
            continue
        kind, _, value = line.partition(",")
        if path.parent.name != "ip" and kind in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-WILDCARD"):
            label = r"[a-z0-9*?-]+" if kind == "DOMAIN-WILDCARD" else r"[a-z0-9-]+"
            if not re.fullmatch(rf"{label}(\.{label})*", value):
                raise ValueError(f"{path.name} 第 {number} 行域名规则无效")
        elif not domains_only and kind in ("IP-CIDR", "IP-CIDR6"):
            try:
                rule_network(line)
            except ValueError:
                raise ValueError(f"{path.name} 第 {number} 行地址段无效") from None
        else:
            raise ValueError(f"{path.name} 第 {number} 行含不支持的规则或指令")
        count += 1
    if not count and path.parent.name != "custom":
        raise ValueError(f"规则集为空 {path.name}")
    return text.strip()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("官方地址发生重定向，请人工核实数据源")


def read_source(url, local, limit):
    if local:
        stream = local.open("rb")
    else:
        if not url.startswith("https://"):
            raise ValueError("只允许通过 HTTPS 下载")
        request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; surge-rules-updater/1.0)"})
        stream = build_opener(NoRedirect).open(request, timeout=60)
    with stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("输入超出体积上限")
    return raw


def save_or_check(path, content, check):
    if path.resolve() != path:
        raise ValueError(f"不接受符号链接 {path.name}")
    if path.is_file() and path.read_text(encoding="utf-8") == content:
        return
    if check:
        raise SystemExit(f"需更新 {path.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8",
                            delete=False) as staged:
        staged.write(content)
    stage = Path(staged.name)
    stage.chmod(0o644)
    stage.replace(path)
