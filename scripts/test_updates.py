"""Exercise update guardrails with in-memory fixtures and no network access."""
import unittest
from unittest.mock import Mock, patch

from build_local import embed_resources, inline_body
from rule_utils import BASE, ROOT, NoRedirect, read_source
from update_ai_rules import check_change as check_voice, voice_rules
from update_cn_ip import check_change as check_apnic, generate
from update_domains import combine, public_providers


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
        spaced = f"  RULE-SET, {BASE}rules/ai/google.list , Google AI\n"
        self.assertEqual(public_providers(spaced), ["ai/google.list"])

    def test_input_limits(self):
        with self.assertRaises(ValueError):
            read_source("http://example.org/", None, 10)
        with self.assertRaises(ValueError):
            read_source("", ROOT / "Surge.conf", 10)
        with self.assertRaises(ValueError):
            NoRedirect().redirect_request(None, None, 302, "", {}, "http://example.org/")

    def test_inline_rejects_profile_directives(self):
        for directive in ("[Proxy]", "  #!include Nodes.local.conf",
                          "RULE-SET,https://example.org/other.list", "domain-set,../other.list",
                          "DOMAIN,example.org,DIRECT", "IP-CIDR,1.1.1.1/32,DIRECT"):
            path = Mock()
            path.read_text.return_value = "DOMAIN,example.org\n" + directive
            with self.subTest(directive=directive), self.assertRaises(ValueError):
                inline_body(path)

    def test_legacy_rejects_invalid_source_before_merging(self):
        for entry in ("DOMAIN-SUFFIX,*.example.org", "DOMAIN,example.org,REJECT",
                      "#!include Nodes.local.conf", "IP-CIDR,1.1.1.1/32", "DOMAIN-SET,other.list"):
            with self.subTest(entry=entry), patch("pathlib.Path.read_text",
                                                 return_value="DOMAIN,example.org\n" + entry):
                with self.assertRaises(ValueError):
                    combine("test", ["ai/openai.list"])

    def test_preview_rejects_external_or_partial_references(self):
        source = BASE + "rules/ai/openai.list"
        for extra in ("RULE-SET,https://example.org/a.list,DIRECT", "RULE-SET,../local.list,DIRECT",
                      f"RULE-SET,{source}?query,DIRECT", "DOMAIN-SET,https://example.org/a,DIRECT",
                      "AND,((RULE-SET,other.list),(DEST-PORT,443)),DIRECT",
                      "[Proxy]\nexample = direct", "group = select, policy-path=https://example.org/p",
                      "  #!include private.conf", "group = select, REJECT, icon-url=https://example.org/a.png"):
            profile = f"[Rule]\nRULE-SET,{source},OpenAI\n{extra}\n"
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                embed_resources(profile)

    def test_preview_ignores_comments_and_reuses_sections(self):
        url = BASE + "rules/ai/openai.list"
        entry = f"RULE-SET, {url} , OpenAI"
        preview = embed_resources(f"# RULE-SET,{BASE}rules/ai/example.list,DIRECT\n[Rule]\n{entry}\n{entry}\n")
        self.assertEqual(preview.count("[Ruleset ai-openai]"), 1)
        self.assertEqual(preview.count("RULE-SET, ai-openai , OpenAI"), 2)

    def test_apnic_collapse_and_country_filter(self):
        result = generate(REPORT)
        self.assertIn("IP-CIDR,1.0.8.0/23\n", result)
        self.assertIn("IP-CIDR6,2400:3200::/32\n", result)
        self.assertEqual(result.count("IP-CIDR"), 2)
        for start in ("1.0.8.0", "1.0.8.128"):
            with self.subTest(start=start), self.assertRaisesRegex(ValueError, "重叠"):
                generate(REPORT.replace("1.0.9.0", start))

    def test_apnic_damage_and_stale_data(self):
        for report in [REPORT.split("apnic|CN|ipv6")[0], REPORT.replace("|5|", "|4|"),
                       REPORT.replace("|3|summary", "|2|summary"), REPORT.replace("|256|", "|0|"),
                       REPORT.replace("|assigned", "|assignd"), REPORT.replace("20261211", "2026111"),
                       REPORT.replace("2400:3200::", "fec0::"), REPORT.replace("2400:3200::", "2400::%en0"),
                       REPORT.replace("1.0.8.0", "10.0.0.0"), REPORT.replace("2400:3200::", "fc00::")]:
            with self.subTest(report=report), self.assertRaises(ValueError):
                generate(report)
        with self.assertRaises(ValueError):
            check_apnic(generate(REPORT), generate(REPORT.replace("20261213", "20261212")))

    def test_apnic_coverage_checked_per_family(self):
        original = generate(REPORT)
        for wider in (original.replace("1.0.8.0/23", "1.0.0.0/16"),
                      original.replace("2400:3200::/32", "2400::/16")):
            with self.assertRaises(ValueError):
                check_apnic(original, wider)
            with self.assertRaises(ValueError):
                check_apnic(wider, original)
        check_apnic(original, generate(REPORT.replace("20261213", "20261214")))

    def test_voice_families_and_deduplication(self):
        v4 = {"ipv4Prefix": "4.150.28.152/32"}
        v6 = {"ipv6Prefix": "2607:6bc0::/48"}
        result = voice(v6, v4, v4)
        self.assertEqual(result.count(",no-resolve"), 2)
        self.assertIn("IP-CIDR,4.150.28.152/32,no-resolve", result)
        self.assertIn("IP-CIDR6,2607:6bc0::/48,no-resolve", result)

    def test_voice_invalid_and_stale_data(self):
        for malformed in (None, {}, {"creationTime": None, "prefixes": []},
                          {"creationTime": "2026-12-11T15:00:00", "prefixes": []}):
            with self.subTest(data=malformed), self.assertRaises(ValueError):
                voice_rules(malformed)
        for records in [[], [{"ipv4Prefix": "10.0.0.1/32"}], [{"ipv4Prefix": "4.0.0.0/8"}],
                        [{"ipv4Prefix": 123}], [{"ipv6Prefix": "4.150.28.152/32"}],
                        [{"ipv6Prefix": "ff00::/48"}], [{"ipv6Prefix": "fec0::/48"}],
                        [{"ipv6Prefix": "2607:6bc0::%scope/48"}]]:
            with self.assertRaises(ValueError):
                voice(*records)
        result = voice({"ipv4Prefix": "4.150.28.152/32"})
        with self.assertRaises(ValueError):
            check_voice(result, result.replace("2026-12-11", "2026-12-10"))
        with self.assertRaises(ValueError):
            check_voice(result, result.split("IP-CIDR")[0])

    def test_voice_coverage_and_overlap(self):
        host = {"ipv4Prefix": "4.150.28.152/32"}
        block = {"ipv4Prefix": "4.150.28.0/24"}
        with self.assertRaises(ValueError):
            check_voice(voice(host), voice(block))
        with self.assertRaises(ValueError):
            voice(host, block)
        check_voice(voice(host), voice({"ipv4Prefix": "4.150.28.153/32"}))
        # A new address family has no historical address count for comparison.
        dual = voice(host, {"ipv6Prefix": "2607:6bc0::/48"})
        check_voice(voice(host), dual)
        with self.assertRaises(ValueError):
            check_voice(dual, voice(host))
