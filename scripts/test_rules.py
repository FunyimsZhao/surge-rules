"""Offline regression checks for this repository's Surge profile and rule subset."""
import re
import struct
import unittest
from fnmatch import fnmatchcase
from hashlib import sha256
from ipaddress import ip_address, ip_network

from build_local import ZH_LABELS, local_profile
from rule_utils import BASE, ROOT, RULES
from update_domains import combined_lists

AI_PROVIDERS = {
    "openai": "OpenAI", "google": "Google AI", "anthropic": "Anthropic",
    "microsoft": "Microsoft AI", "meta": "Meta AI", "perplexity": "Perplexity",
    "mistral": "Mistral AI", "spacex": "SpaceX AI", "quora": "Quora AI",
}
AI_GROUPS = set(AI_PROVIDERS.values()) | {"AI (Global)"}
APPLE_AI = "Apple Intelligence"
APPLE_AI_HOSTS = (
    ("DOMAIN", "guzzoni.apple.com"),
    ("DOMAIN-WILDCARD", "*.smoot.apple.com"),
    ("DOMAIN", "apple-relay.cloudflare.com"),
    ("DOMAIN", "apple-relay.fastly-edge.com"),
    ("DOMAIN", "cp4.cloudflare.com"),
    ("DOMAIN", "apple-relay.apple.com"),
)


def active(text):
    for line in text.splitlines():
        value = line.strip()
        if value and not value.startswith(("#", "//", ";")):
            yield value


def matches(kind, pattern, host):
    if kind == "DOMAIN-SUFFIX":
        return host == pattern or host.endswith("." + pattern)
    if kind == "DOMAIN-WILDCARD":
        return fnmatchcase(host, pattern)
    return host == pattern


class ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = (ROOT / "Surge.conf").read_text(encoding="utf-8")
        cls.preview = local_profile()
        cls.preview_zh = local_profile("zh")
        cls.groups, cls.domains, cls.networks, cls.files = {}, [], [], []
        section = None
        for line in active(cls.profile):
            if line.startswith("["):
                section = line
            elif section == "[Proxy Group]":
                name, params = line.split(" = ")
                if name in cls.groups:
                    raise ValueError(f"重复组名 {name}")
                cls.groups[name] = params.split(", ")
            elif section == "[Rule]":
                cls.files.append([field.strip() for field in line.split(",")])
        if cls.files[-1] != ["FINAL", "Default Proxy", "dns-failed"]:
            raise ValueError("主配置末尾必须为 FINAL,Default Proxy,dns-failed")
        for kind, url, group, *options in cls.files[:-1]:
            if kind in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-WILDCARD"):
                if options not in ([], ["extended-matching"]):
                    raise ValueError(f"主配置内联域名规则参数无效 {url}")
                cls.domains.append((kind, url, group, ROOT / "Surge.conf"))
                continue
            if kind == "PROCESS-NAME":
                if options:
                    raise ValueError(f"进程规则含未知参数 {url}")
                continue
            if kind != "RULE-SET":
                raise ValueError(f"主配置含未受检的规则类型 {kind}")
            if url == "LAN":
                if options != ["no-resolve"]:
                    raise ValueError("LAN 规则必须带 no-resolve")
                continue
            if options not in ([], ["extended-matching"], ["no-resolve"]):
                raise ValueError(f"规则集参数无效 {url}")
            if not re.fullmatch(re.escape(BASE) + r"rules/[a-z]+/[a-z0-9-]+\.list", url):
                raise ValueError("规则集必须来自本仓库的公开路径")
            path = ROOT / url[len(BASE):]
            for entry in active(path.read_text(encoding="utf-8")):
                rule, value, *flags = entry.split(",")
                if rule in ("IP-CIDR", "IP-CIDR6"):
                    net = ip_network(value)
                    if rule != {4:"IP-CIDR", 6:"IP-CIDR6"}[net.version]:
                        raise ValueError(f"{path.name} IP 地址族不符")
                    cls.networks.append((net, group, path, flags, options))
                elif rule in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-WILDCARD") and not flags:
                    cls.domains.append((rule, value, group, path))
                else:
                    raise ValueError(f"{path.name} 含未知规则或策略参数")

    def test_public_template(self):
        general, proxies = self.profile.split("\n[Proxy]\n")
        self.assertFalse(any(active(proxies.split("[Proxy Group]")[0])), "公开模板不得含节点")
        private = r"(?im)^\s*#!|policy-path\s*=|\[(?:MITM|Script)\]"
        self.assertFalse(bool(re.search(private, self.profile)), "检查本地引用、订阅或脚本")
        for setting in ("encrypted-dns-skip-cert-verification = false",
                        "udp-policy-not-supported-behaviour = REJECT",
                        "icmp-forwarding = false",
                        "allow-wifi-access = false", "allow-hotspot-access = false",
                        "ipv6-vif = auto"):
            self.assertIn(setting, list(active(general)))
        listeners = r"(?im)^\s*(?:http-api|external-controller|http-listen|socks5-listen)\s*="
        self.assertFalse(bool(re.search(listeners, general)), "检查管理端口或代理监听")
        self.assertRegex(general, r"(?m)^encrypted-dns-server = https://[^, ]+(, https://[^, ]+)*$")

    def test_public_resources_have_no_node_credentials(self):
        sensitive = re.compile(
            r"(?i)(?:vless|vmess|trojan|ss|tuic|hysteria2)://[a-z0-9_+%-]+"
            r"|https?://[^/\s]+@|-----BEGIN [^-]*PRIVATE KEY-----"
            r"|(?:password|private-key|api-key)\s*=\s*[^\s,]+")
        for path in [ROOT / "Surge.conf", ROOT / "Surge-AI-Strict.conf", *RULES.glob("*/*.list")]:
            if path.name.endswith(".local.list"):
                continue
            self.assertFalse(bool(sensitive.search(path.read_text(encoding="utf-8"))), path.name)

    def test_policy_choices_and_cycles(self):
        builtins = {"DIRECT", "REJECT"}
        known = set(self.groups) | builtins
        edges = {}
        for name, params in self.groups.items():
            self.assertEqual(params[0], "select")
            choices = {v for v in params[1:] if "=" not in v}
            self.assertTrue(choices <= known, name)
            if name not in AI_GROUPS and name != APPLE_AI:
                self.assertTrue(builtins <= choices, name)
                self.assertIn("include-all-proxies=true" if name == "Default Proxy" else "include-other-group=Default Proxy", params)
            self.assertEqual(sum(v.startswith("category=") for v in params), 1)
            edges[name] = (choices | {v.split("=")[1] for v in params if v.startswith("include-other-group=")}) - builtins
        def visit(name, seen):
            self.assertNotIn(name, seen, name)
            for other in edges[name]:
                visit(other, seen | {name})
        for name in edges:
            visit(name, set())
        for _, _, policy, *_ in self.files[:-1]:
            self.assertIn(policy, known)
        used = {row[2] for row in self.files[:-1]} | set().union(*edges.values())
        self.assertFalse(self.groups.keys() - used)
        for group in self.groups:
            policy = group
            while policy in self.groups:
                policy = self.groups[policy][1]
            direct = group.endswith(" (CN)")
            self.assertEqual(policy, "DIRECT" if direct else "REJECT", group)
        for group, parent in {"OpenAI":"AI (Global)", "YouTube":"Video (Global)", "GitHub":"Dev Tools (Global)",
                              "Bilibili (CN)":"Video (CN)"}.items():
            self.assertEqual(self.groups[group][1], parent)

    def test_menu_languages_preserve_routes(self):
        categories = {p.split("=", 1)[1] for params in self.groups.values()
                      for p in params if p.startswith("category=")}
        self.assertEqual(categories, {"General", "AI Providers", "Media", "Dev & Platforms", "Social & Payments"})
        self.assertTrue(all(name.isascii() for name in self.groups))
        en, rules = self.preview.split("[Ruleset ", 1)
        zh, translated_rules = self.preview_zh.split("[Ruleset ", 1)
        self.assertEqual(rules, translated_rules)
        self.assertIn("[General]", zh)
        self.assertIn("海外 AI = select, REJECT, include-all-proxies=true", zh)
        self.assertIn("Apple 智能 = select, REJECT, include-all-proxies=true, category=开发与系统,", zh)
        self.assertIn("DOMAIN,apple-relay.apple.com,Apple 智能,extended-matching", zh)
        self.assertIn("FINAL,默认代理,dns-failed", zh)
        for english, chinese in ZH_LABELS.items():
            self.assertIn(chinese, zh)
            zh = zh.replace(chinese, english)
        self.assertEqual(list(active(zh)), list(active(en)))

    def test_ai_only_allows_proxies_or_rejection(self):
        # Reject indirect DIRECT paths too, including recursive member imports.
        for name in AI_GROUPS:
            routing = [p for p in self.groups[name] if not p.startswith(("icon-url=", "category="))]
            if name == "AI (Global)":
                self.assertEqual(routing, ["select", "REJECT", "include-all-proxies=true"])
            else:
                self.assertEqual(routing, ["select", "AI (Global)", "REJECT", "include-other-group=AI (Global)"], name)

    def test_apple_intelligence_only_allows_proxies_or_rejection(self):
        self.assertEqual({name for name in self.groups if name.startswith("Apple ")},
                         {"Apple (CN)", "Apple (Global)", APPLE_AI})
        params = self.groups[APPLE_AI]
        self.assertIn("category=Dev & Platforms", params)
        routing = [p for p in params if not p.startswith(("icon-url=", "category="))]
        self.assertEqual(routing, ["select", "REJECT", "include-all-proxies=true"])
        self.assertEqual([(k, host) for k, host, g, _ in self.domains if g == APPLE_AI],
                         list(APPLE_AI_HOSTS))
        for host in ("smoot.apple.com", "api.smoot.apple.com.example", "apple-relay.apple.com.cn",
                     "cp4.cloudflare.com.example", "www.cloudflare.com", "other.fastly-edge.com",
                     "other.apple.com", "swcdn.apple.com", "updates.cdn-apple.com", "api.openai.com"):
            self.assertFalse(any(matches(k, p, host) for k, p, g, _ in self.domains if g == APPLE_AI), host)

    def test_offline_template_preserves_every_rule(self):
        sections = re.split(r"(?m)^\[Ruleset ([^\]]+)\]\n", self.preview)
        rules = list(active(sections[0].split("[Rule]\n")[1]))
        embedded = dict(zip(sections[1::2], sections[2::2]))
        self.assertEqual(len(embedded), len(sections[1::2]), "内嵌规则集重名")
        self.assertEqual(len(rules), len(self.files))
        for original, local in zip(self.files, rules):
            expected = original.copy()
            if original[0] == "RULE-SET" and original[1] != "LAN":
                path = ROOT / original[1][len(BASE):]
                name = f"{path.parent.name}-{path.stem}"
                expected[1] = name
                self.assertEqual(embedded.pop(name).strip(),
                                 path.read_text(encoding="utf-8-sig").strip(), name)
            self.assertEqual([field.strip() for field in local.split(",")], expected)
        self.assertFalse(embedded, "存在未引用的内嵌规则集")
        self.assertNotIn(BASE, self.preview)

    def test_strict_session_has_no_direct_route(self):
        text = (ROOT / "Surge-AI-Strict.conf").read_text(encoding="utf-8")
        self.assertNotRegex(text, r"(?im)^\s*#!")
        lines = list(active(text))
        self.assertEqual(lines[lines.index("[Proxy]"):], [
            "[Proxy]", "[Proxy Group]", "AI (Global) = select, REJECT, include-all-proxies=true",
            "[Rule]", "RULE-SET,LAN,REJECT,no-resolve", "FINAL,AI (Global),dns-failed"])
        for option in ("encrypted-dns-follow-outbound-mode = true",
                       "encrypted-dns-skip-cert-verification = false",
                       "udp-policy-not-supported-behaviour = REJECT",
                       "icmp-forwarding = false", "include-all-networks = true",
                       "hijack-dns = *:53", "ipv6-vif = auto"):
            self.assertIn(option, lines)
        self.assertFalse(any("DIRECT" in row or row.startswith(("skip-proxy", "tun-excluded-routes"))
                             for row in lines))

    def test_icons(self):
        seen = set()
        for name, params in self.groups.items():
            url, = [s[len("icon-url="):] for s in params if s.startswith("icon-url=")]
            self.assertRegex(url, "^" + re.escape(BASE) + r"icons/[a-z0-9-]+\.png$")
            image = (ROOT / url[len(BASE):]).read_bytes()
            self.assertEqual(image[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">IIBB", image[16:26]), (144, 144, 8, 6))
            digest = sha256(image).digest()
            self.assertNotIn(digest, seen, name)
            seen.add(digest)

    def test_resources_and_priority(self):
        domains = [["RULE-SET", BASE + f"rules/ai/{slug}.list", group, "extended-matching"]
                   for slug, group in AI_PROVIDERS.items()]
        ips = [["RULE-SET", BASE + "rules/ip/openai-voice.list", "OpenAI", "no-resolve"],
               ["RULE-SET", BASE + "rules/ip/anthropic.list", "Anthropic", "no-resolve"]]
        apple = [[kind, host, APPLE_AI, "extended-matching"] for kind, host in APPLE_AI_HOSTS]
        protected = apple + domains + ips
        self.assertEqual(self.files[:len(protected)], protected)
        first_custom = next(i for i, row in enumerate(self.files) if "/rules/custom/" in row[1])
        processes = self.files[len(protected):first_custom]
        for kind, executable, group in processes:
            self.assertEqual(kind, "PROCESS-NAME")
            self.assertIn(group, AI_GROUPS)
            self.assertNotIn("*", executable)
        for app, group in (("ChatGPT", "OpenAI"), ("Codex", "OpenAI"), ("Claude", "Anthropic"),
                           ("Gemini", "Google AI"), ("Antigravity", "Google AI"), ("Cursor", "SpaceX AI")):
            self.assertIn(["PROCESS-NAME", f"/Applications/{app}.app/", group], processes)
        self.assertEqual(self.files[first_custom:first_custom+2], [
            ["RULE-SET", BASE+"rules/custom/proxy.list", "Default Proxy", "no-resolve"],
            ["RULE-SET", BASE+"rules/custom/direct.list", "DIRECT", "no-resolve"]])
        self.assertEqual(self.files[-3:], [
            ["RULE-SET", "LAN", "DIRECT", "no-resolve"],
            ["RULE-SET", BASE+"rules/ip/cn.list", "DIRECT"], ["FINAL", "Default Proxy", "dns-failed"]])
        urls = [u for k,u,*_ in self.files if k == "RULE-SET" and u != "LAN"]
        self.assertEqual(len(set(urls)), len(urls))
        legacy = combined_lists()
        public = {p for p in RULES.glob("*/*.list") if not p.name.endswith(".local.list")}
        self.assertEqual({ROOT / u[len(BASE):] for u in urls}, public - legacy.keys())
        for path, generated in legacy.items():
            self.assertEqual(path.read_text(encoding="utf-8"), generated)

    def test_domain_priority(self):
        previous = []
        for kind, pattern, group, path in self.domains:
            if path.parent == RULES / "custom":
                continue
            self.assertRegex(pattern, r"^[a-z0-9*?-]+(\.[a-z0-9*?-]+)*$")
            for before, old, source in previous:
                if before == "DOMAIN" and kind != "DOMAIN":
                    continue
                self.assertFalse(matches(before, old, pattern),
                                 f"{source.name} {old} 遮盖 {path.name} {pattern}")
            previous.append((kind, pattern, path))

    def test_domain_examples(self):
        examples = {
            "OpenAI":"chatgpt.com api.openai.com", "Anthropic":"api.anthropic.com",
            "SpaceX AI":"grok.com api.x.ai cursor.com", "Meta AI":"muse.ai meta.ai",
            "Mistral AI":"api.mistral.ai", "Quora AI":"poe.com", "Perplexity":"www.perplexity.ai",
            "Google AI":"gemini.google.com us-central1-aiplatform.googleapis.com",
            "Google":"accounts.google.com maps.googleapis.com", "GitHub":"api.github.com raw.githubusercontent.com ghcr.io",
            "Microsoft AI":"copilot.microsoft.com copilot-proxy.githubusercontent.com",
            "Microsoft (Global)":"login.microsoftonline.com login.windows.net", "Microsoft (CN)":"login.partner.microsoftonline.cn",
            "AI (CN)":"yiyan.baidu.com", "Video (CN)":"v.qq.com", "Video (Global)":"bilibili.tv",
            "YouTube":"youtubei.googleapis.com yt3.googleusercontent.com", "Bilibili (CN)":"a.bilivideo.cn",
            "Dev Tools (Global)":"registry.npmjs.org pypi.org", "Social (Global)":"discord.gg x.com", "Telegram":"t.me",
            APPLE_AI:"guzzoni.apple.com api.smoot.apple.com apple-relay.apple.com "
                     "apple-relay.cloudflare.com apple-relay.fastly-edge.com cp4.cloudflare.com",
            "Apple (Global)":"apple.com www.apple.com idmsa.apple.com gsa.apple.com appleid.cdn-apple.com "
                             "apps.apple.com amp-api.apps.apple.com account.apple.com www.icloud.com "
                             "tv.apple.com music.apple.com podcasts.apple.com books.apple.com "
                             "testflight.apple.com swcdn.apple.com apple.news www.apple.news",
            "Apple (CN)":"www.apple.com.cn icloud.com.cn www.icloud-content.com.cn",
            "Shopping (CN)":"www.taobao.com", "Shopping (Global)":"amazon.co.jp", "PayPal":"paypal.me",
            "Gaming (CN)":"lol.qq.com", "Gaming (Global)":"store.steampowered.com", "DIRECT":"example.cn",
            "Default Proxy":"wikipedia.org", None:"notgithub.com github.com.example updates.cdn-apple.com"}
        for expected, hosts in examples.items():
            for host in hosts.split():
                found = next((g for k,p,g,f in self.domains if f.parent != RULES / "custom" and matches(k,p,host)), None)
                self.assertEqual(found, expected, host)

    def test_ai_service_endpoints_and_shared_hosts(self):
        # Check the provider boundary without prescribing the user's custom routes.
        examples = {
            "Google AI": [region + "discoveryengine" + tls + ".googleapis.com"
                          for region in ("", "us-", "eu-") for tls in ("", ".mtls")],
            "Microsoft AI": ["copilot.cloud.microsoft"] + [
                "production-copilot-host" + region + ".webpubsub.azure.com"
                for region in ("", "-centralus", "-centralus-02", "-eastasia",
                               "-austriaeast", "-westus", "-westus3")],
            "SpaceX AI": ["agent-stores.s3.us-east-1.amazonaws.com",
                          "agent-stores.s3.amazonaws.com", "cursor.blob.core.windows.net"],
            "Google": ["storage.googleapis.com", "accounts.google.com"],
            "GitHub": ["api.github.com", "github.com"],
            "Microsoft (Global)": ["login.microsoftonline.com"],
        }
        def first(host):
            return next((g for k, p, g, path in self.domains
                         if path.parent != RULES / "custom" and matches(k, p, host)), None)

        for policy, hosts in examples.items():
            for host in hosts:
                self.assertEqual(first(host), policy, host)
        for host in ("other.webpubsub.azure.com", "other.s3.amazonaws.com",
                     "other.blob.core.windows.net", "outlook.cloud.microsoft"):
            self.assertNotIn(first(host), AI_GROUPS, host)

    def test_ip_ranges(self):
        public = []
        for net, group, path, flags, options in self.networks:
            if path.parent == RULES / "custom":
                continue
            self.assertTrue(net.is_global and not net.is_multicast and not net.is_reserved, net)
            expected = [] if path == RULES / "ip/cn.list" else ["no-resolve"]
            self.assertEqual(flags, expected, path)
            self.assertEqual(options, expected, path)
            public.append((net, group))
        ordered = sorted(public, key=lambda x:(x[0].version, int(x[0].network_address)))
        for (a,_), (b,_) in zip(ordered, ordered[1:]):
            self.assertFalse(a.overlaps(b), f"{a} 与 {b} 重叠")
        for addr, expected in [("223.5.5.5","DIRECT"), ("2400:3200::1","DIRECT"),
                               ("149.154.160.1","Telegram"), ("2001:b28:f23c::1","Telegram"),
                               ("160.79.104.1","Anthropic"), ("2607:6bc0::1","Anthropic"),
                               ("1.1.1.1",None), ("2606:4700:4700::1111",None)]:
            target = ip_address(addr)
            self.assertEqual(next((g for n,g in public if target in n), None), expected, addr)
        self.assertTrue(any(group == "OpenAI" for _,group in public))
