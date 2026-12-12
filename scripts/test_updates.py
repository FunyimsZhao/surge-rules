"""Exercise update guardrails with in-memory fixtures and no network access."""
import unittest
from unittest.mock import Mock

from build_local import inline_body
from rule_utils import BASE, ROOT, NoRedirect, read_source
from update_ai_rules import check_change as check_voice, voice_rules
from update_cn_ip import check_change as check_apnic, generate
from update_domains import public_providers


REPORT = """2|apnic|20261213|5|19830613|20261211|+1000
apnic|*|asn|*|1|summary
apnic|*|ipv4|*|3|summary
apnic|*|ipv6|*|1|summary
apnic|JP|asn|173|1|20020801|allocated
apnic|CN|ipv4|1.0.8.0|256|20100101|allocated
apnic|CN|ipv4|1.0.9.0|256|20100101|assigned
apnic|JP|ipv4|1.0.10.0|256|20100101|allocated
apnic|CN|ipv6|2400:3200::|32|20100101|allocated
"""


def voice(*prefixes):
    return voice_rules({"creationTime": "2026-12-11T15:00:00Z", "prefixes": list(prefixes)})


class UpdateTests(unittest.TestCase):
    def test_private_lists_never_merged(self):
        profile = (f"RULE-SET,{BASE}rules/ai/openai.list,OpenAI\n"
                   f"RULE-SET,{BASE}rules/ai/private.local.list,OpenAI\n"
                   f"RULE-SET,{BASE}rules/ai/../private.list,OpenAI\n"
                   f"# RULE-SET,{BASE}rules/ai/unused.list,OpenAI\n"
                   "RULE-SET,https://example.org/rules/ai/untrusted.list,OpenAI")
        self.assertEqual(public_providers(profile), ["ai/openai.list"])

    def test_input_limits(self):
        with self.assertRaises(ValueError):
            read_source("http://example.org/", None, 10)
        with self.assertRaises(ValueError):
            read_source("", ROOT / "Surge.conf", 10)
        with self.assertRaises(ValueError):
            NoRedirect().redirect_request(None, None, 302, "", {}, "http://example.org/")

    def test_inline_rejects_profile_directives(self):
        for directive in ("[Proxy]", "  #!include Nodes.local.conf"):
            path = Mock()
            path.read_text.return_value = "DOMAIN,example.org\n" + directive
            with self.assertRaises(ValueError):
                inline_body(path)

    def test_apnic_collapse_and_country_filter(self):
        result = generate(REPORT)
        self.assertIn("IP-CIDR,1.0.8.0/23\n", result)
        self.assertIn("IP-CIDR6,2400:3200::/32\n", result)
        self.assertEqual(result.count("IP-CIDR"), 2)

    def test_apnic_damage_and_stale_data(self):
        for report in [REPORT.split("apnic|CN|ipv6")[0], REPORT.replace("|5|", "|4|"),
                       REPORT.replace("|3|summary", "|2|summary"), REPORT.replace("|256|", "|0|"),
                       REPORT.replace("1.0.8.0", "10.0.0.0"), REPORT.replace("2400:3200::", "fc00::")]:
            with self.assertRaises(ValueError):
                generate(report)
        with self.assertRaises(ValueError):
            check_apnic(generate(REPORT), generate(REPORT.replace("20261213", "20261212")))

    def test_voice_families_and_deduplication(self):
        v4 = {"ipv4Prefix": "4.150.28.152/32"}
        v6 = {"ipv6Prefix": "2607:6bc0::/48"}
        result = voice(v6, v4, v4)
        self.assertEqual(result.count(",no-resolve"), 2)
        self.assertIn("IP-CIDR,4.150.28.152/32,no-resolve", result)
        self.assertIn("IP-CIDR6,2607:6bc0::/48,no-resolve", result)

    def test_voice_invalid_and_stale_data(self):
        for records in [[], [{"ipv4Prefix": "10.0.0.1/32"}], [{"ipv4Prefix": "4.0.0.0/8"}],
                        [{"ipv4Prefix": 123}], [{"ipv6Prefix": "4.150.28.152/32"}],
                        [{"ipv6Prefix": "ff00::/48"}]]:
            with self.assertRaises(ValueError):
                voice(*records)
        result = voice({"ipv4Prefix": "4.150.28.152/32"})
        with self.assertRaises(ValueError):
            check_voice(result, result.replace("2026-12-11", "2026-12-10"))
        with self.assertRaises(ValueError):
            check_voice(result, result.split("IP-CIDR")[0])
