import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request
from urllib.error import URLError
from check_profile import (validate, safe_external, internal, graph, svg_check,
                           heading_slug, validate_navigation, validate_case_navigation, SHOWCASE_IMAGES,
                           SHOWCASE_SOURCES, PORTAL_URL, WEBSITE_URL, CONTACT_URL, CONTACT_LABELS, verify_showcase_image,
                           SafeRedirect, main)


class CredentialPlacementTests(unittest.TestCase):
    def test_certificate_is_visible_before_navigation(self):
        root = Path(__file__).resolve().parents[1]
        target = "credentials/vk-education-devops-sre-2026.pdf"
        self.assertTrue((root / target).is_file())
        for name in ("README.md", "README.en.md", "PORTFOLIO.md", "PORTFOLIO.en.md"):
            with self.subTest(name=name):
                body = (root / name).read_text(encoding="utf-8")
                navigation = "**Navigation:**" if name.endswith(".en.md") else "**Навигация:**"
                self.assertIn(f"]({target})", body.split(navigation, 1)[0])
                if name.startswith("PORTFOLIO"):
                    self.assertGreaterEqual(body.count(f"]({target})"), 2)


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for directory in ("", "assets"):
            for name in (("README", "PORTFOLIO", "AGENTS", "ACTIVITY", "CASES", "ECOSYSTEM", "SHOWCASE", "IDENTITY", "RESEARCH", "WEBSITE", "PROJECT-STATUS") if not directory else ("README",)):
                self.write(f"{directory + '/' if directory else ''}{name}.md",
                           f"[English]({name}.en.md)\n\n# Русский\n")
                self.write(f"{directory + '/' if directory else ''}{name}.en.md",
                           f"[Русский]({name}.md)\n\n# English\n")
        for theme in ("dark", "light"):
            self.write(f"assets/test-{theme}.svg",
                       '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><path d="M0 0"/></svg>')
        for name in ("README.md", "README.en.md", "PORTFOLIO.md", "PORTFOLIO.en.md"):
            with (self.root / name).open("a", encoding="utf-8") as f:
                f.write('<picture><source media="(prefers-color-scheme: dark)" srcset="assets/test-dark.svg">'
                        '<source media="(prefers-color-scheme: light)" srcset="assets/test-light.svg">'
                        '<img src="assets/test-dark.svg" alt="Test"></picture>\n')
                top = "Русский" if not name.endswith(".en.md") else "English"
                target = name.replace("README", "PORTFOLIO") if name.startswith("README") else name.replace("PORTFOLIO", "README")
                f.write(f"\n[Related]({target})\n")
                suffix = ".en.md" if name.endswith(".en.md") else ".md"
                f.write(f"\n[Activity](ACTIVITY{suffix}) · [Cases](CASES{suffix}) · [Ecosystem](ECOSYSTEM{suffix}) · [Demos](SHOWCASE{suffix})\n")
                f.write("\n" + " · ".join(
                    f"[Section {n}](#0{n}--section-{n})" for n in range(1, 6)
                ) + "\n")
                for n in range(1, 6):
                    f.write(f"\n## 0{n} / Section {n}\n")
                f.write(f"\n[Top](#{top.lower()})\n")

        for suffix in (".md", ".en.md"):
            for name in ("README", "PORTFOLIO", "CASES"):
                label = CONTACT_LABELS["en" if suffix == ".en.md" else "ru"]
                with (self.root / (name + suffix)).open("a", encoding="utf-8") as f:
                    f.write(f"\n[{label}]({CONTACT_URL})\n")
            for name in ("README", "WEBSITE"):
                with (self.root / (name + suffix)).open("a", encoding="utf-8") as f:
                    f.write(f"\n[Website]({WEBSITE_URL})\n")
            with (self.root / ("AGENTS" + suffix)).open("a", encoding="utf-8") as f:
                f.write(f"\n[Website](WEBSITE{suffix})\n")
            with (self.root / ("WEBSITE" + suffix)).open("a", encoding="utf-8") as f:
                f.write(f"\n[Portfolio](PORTFOLIO{suffix})\n")
            for name in ("PORTFOLIO", "AGENTS"):
                with (self.root / (name + suffix)).open("a", encoding="utf-8") as f:
                    f.write(f"\n[Identity](IDENTITY{suffix})\n[Research](RESEARCH{suffix})\n")
            with (self.root / ("RESEARCH" + suffix)).open("a", encoding="utf-8") as f:
                f.write(f"\n[Portfolio](PORTFOLIO{suffix})\n[Cases](CASES{suffix})\n")
            with (self.root / ("IDENTITY" + suffix)).open("a", encoding="utf-8") as f:
                f.write(f"\n[Portfolio](PORTFOLIO{suffix})\n[Visual system](assets/README{suffix})\n")
            for name in ("ACTIVITY", "CASES"):
                with (self.root / (name + suffix)).open("a", encoding="utf-8") as f:
                    f.write(f"\n[Ecosystem](ECOSYSTEM{suffix})\n")
                    if name == "CASES":
                        f.write(f"[Demos](SHOWCASE{suffix})\n")
                        cases = ("TESSERA", "21%", "YAPLIX", "tinvest-devkit", "TalonSQU")
                        for case in cases:
                            slug = case.lower().replace("%", "") + "--example"
                            f.write(f"[Case {case}](#{slug})\n")
                        for case in cases:
                            f.write(f"\n## {case} — Example\n")
                        top = "english" if suffix == ".en.md" else "русский"
                        f.write(f"\n[Top](#{top})\n")
            en = suffix == ".en.md"
            with (self.root / ("ECOSYSTEM" + suffix)).open("a", encoding="utf-8") as f:
                labels = ("TalonSQU", "Engineering tools" if en else "Инструменты разработки",
                          "Applied projects" if en else "Прикладные проекты",
                          "TESSERA", "YAPLIX", "tinvest-devkit", "21%")
                f.write("\n" + chr(96)*3 + "mermaid\ngraph TD\n")
                for node, label in zip("ABCDGHI", labels):
                    f.write(f'    {node}["{label}"]\n')
                for edge in ("A --> B", "A --> C", "B --> D",
                             "C --> G", "C --> H", "C --> I"):
                    f.write(f"    {edge}\n")
                f.write(chr(96)*3 + "\n")
                for page in ("README", "PORTFOLIO", "ACTIVITY", "CASES"):
                    f.write(f"[{page}]({page}{suffix})\n")
                for project in ("TESSERA", "YAPLIX",
                                "tinvest-devkit", "21percent"):
                    f.write(f"[{project}](https://github.com/TalonSQU/{project})\n")

            with (self.root / ("SHOWCASE" + suffix)).open("a", encoding="utf-8") as f:
                for page in ("README", "PORTFOLIO", "ACTIVITY", "CASES", "ECOSYSTEM"):
                    f.write(f"[{page}]({page}{suffix})\n")
                for url in sorted(SHOWCASE_SOURCES | {PORTAL_URL}):
                    f.write(f"[Evidence]({url})\n")
                for url, (_, _, _, _, width) in SHOWCASE_IMAGES.items():
                    f.write(f'<img src="{url}" alt="Screenshot" width="{width}">\n')

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def errors(self):
        return validate(self.root)[0]

    def test_valid(self):
        self.assertEqual(self.errors(), [])

    def test_pinned_bilingual_evidence_link_parity(self):
        base = "https://github.com/TalonSQU/TalonSQU/blob/" + "a" * 40 + "/"
        urls = (base + "WEBSITE.md", base + "WEBSITE.en.md")
        for suffix in (".md", ".en.md"):
            with (self.root / ("CASES" + suffix)).open("a", encoding="utf-8") as f:
                f.write("\n" + " · ".join(f"[Evidence]({url})" for url in urls) + "\n")
        self.assertEqual(self.errors(), [])
        p = self.root / "CASES.en.md"
        text = p.read_text(encoding="utf-8")
        for changed in (
                text.replace(urls[0], base.replace("a" * 40, "b" * 40) + "WEBSITE.md"),
                text.replace(f"[Evidence]({urls[0]}) · ", ""),
                text.replace(urls[0], urls[1])):
            p.write_text(changed, encoding="utf-8")
            self.assertTrue(any("link targets differ" in e for e in self.errors()))

    def test_case_index_navigation(self):
        path = self.root / "CASES.md"
        original = path.read_text(encoding="utf-8")
        self.assertEqual(len(validate_case_navigation(original)), 6)
        for changed in (
                original.replace("#21--example", "#21%--example", 1),
                original.replace("[Case YAPLIX](#yaplix--example)\n", "", 1),
                original.replace("#tessera--example", "#yaplix--example", 1),
                original.replace("## 21% — Example", "## YAPLIX — Example", 1),
                original.replace("[Top](#русский)", "[Top](#missing)", 1)):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                validate_case_navigation(changed)
        path.write_text(original.replace("#21--example", "#missing", 1), encoding="utf-8")
        self.assertTrue(any("CASES.md" in error for error in self.errors()))

    def test_retired_project_links_rejected(self):
        for url in ("https://github.com/TalonSQU/FlowParity",
                    "https://github.com/talonsqu/flowparity/blob/main/README.md",
                    "https://github.com/TalonSQU/FlowParity/releases/tag/v0.0.1",
                    "https://github.com/TalonSQU/ScopeAnchor",
                    "https://github.com/talonsqu/scopeanchor/blob/main/README.md"):
            self.assertFalse(safe_external(url))
        self.assertTrue(safe_external("https://github.com/TalonSQU/TESSERA/tree/main/skills/flow-parity"))

    def test_checked_in_profile(self):
        # Validate real documents in addition to the synthetic negative fixtures.
        root = Path(__file__).resolve().parents[1]
        errors, _, _, _ = validate(root)
        self.assertEqual(errors, [])

    def test_missing_pair(self):
        (self.root / "AGENTS.en.md").unlink()
        self.assertTrue(any("missing language pair" in e for e in self.errors()))

    def test_missing_link(self):
        with (self.root / "AGENTS.md").open("a", encoding="utf-8") as f:
            f.write("[missing](missing.md)\n")
        self.assertTrue(any("missing or out-of-scope" in e for e in self.errors()))

    def test_link_parity(self):
        with (self.root / "AGENTS.md").open("a", encoding="utf-8") as f:
            f.write("[extra](README.md)\n")
        self.assertTrue(any("link targets differ" in e for e in self.errors()))

    def test_escape(self):
        with self.assertRaises(ValueError):
            internal(self.root, self.root / "README.md", "../outside")

    def test_external_allowlist(self):
        self.assertTrue(safe_external("https://github.com/TalonSQU/TESSERA"))
        for url in ("http://github.com/x", "https://github.com.evil.example/x",
                    "https://user@github.com/x", "https://github.com/x?token=foo"):
            self.assertFalse(safe_external(url))

    def test_svg_active(self):
        p = self.root / "assets/test-dark.svg"
        p.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><script/></svg>')
        with self.assertRaises(ValueError):
            svg_check(p)

    def test_missing_theme(self):
        (self.root / "assets/test-light.svg").unlink()
        self.assertTrue(any("missing theme counterpart" in e for e in self.errors()))

    def test_bad_graph(self):
        fence = chr(96) * 3
        with self.assertRaises(ValueError):
            graph(fence + 'mermaid\n    A["Start"]\n    A --> B\n' + fence)

    def test_missing_alt(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace('alt="Test"', 'alt=""'), encoding="utf-8")
        self.assertTrue(any("text alternative" in e for e in self.errors()))

    def test_heading_slug_unicode(self):
        self.assertEqual(heading_slug("01 / Ключевые проекты"), "01--ключевые-проекты")
        self.assertEqual(heading_slug("Engineering portfolio"), "engineering-portfolio")

    def test_navigation_missing_heading(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("## 03 / Section 3", "## Section 3"),
                     encoding="utf-8")
        self.assertTrue(any("navigation heading" in e for e in self.errors()))

    def test_navigation_wrong_order(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("#01--section-1)", "#02--section-2)"),
                     encoding="utf-8")
        self.assertTrue(any("five sections in order" in e for e in self.errors()))

    def test_navigation_duplicate_heading(self):
        p = self.root / "README.md"
        with p.open("a", encoding="utf-8") as f:
            f.write("\n## 03 / Section 3\n")
        self.assertTrue(any("duplicate or reordered" in e for e in self.errors()))

    def test_navigation_missing_fragment(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("#03--section-3)", "#03--missing)"),
                     encoding="utf-8")
        self.assertTrue(any("missing navigation heading" in e for e in self.errors()))

    def test_navigation_wrong_top(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("#русский)", "#01--section-1)"),
                     encoding="utf-8")
        self.assertTrue(any("return to top" in e for e in self.errors()))

    def test_navigation_legacy_anchor(self):
        p = self.root / "README.md"
        with p.open("a", encoding="utf-8") as f:
            f.write('\n<a name="portfolio-top"></a>\n')
        self.assertTrue(any("legacy navigation anchor" in e for e in self.errors()))

    def test_overview_missing_detail(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[Related](PORTFOLIO.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing full portfolio link" in e for e in self.errors()))

    def test_detail_missing_overview(self):
        p = self.root / "PORTFOLIO.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[Related](README.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing overview return link" in e for e in self.errors()))

    def test_detail_bad_navigation(self):
        p = self.root / "PORTFOLIO.en.md"
        p.write_text(p.read_text(encoding="utf-8").replace("#03--section-3)", "#03--missing)"),
                     encoding="utf-8")
        self.assertTrue(any("missing navigation heading" in e for e in self.errors()))

    def test_overview_heading_jump(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("# Русский\n", "# Русский\n\n### Skipped\n"),
                     encoding="utf-8")
        self.assertTrue(any("skipped heading level" in e for e in self.errors()))

    def test_overview_long_form(self):
        p = self.root / "README.md"
        with p.open("a", encoding="utf-8") as f:
            f.write("\n<!-- public-stats:start -->\n")
        self.assertTrue(any("long-form content" in e for e in self.errors()))

    def test_overview_word_budget(self):
        p = self.root / "README.md"
        with p.open("a", encoding="utf-8") as f:
            f.write(" word" * 451)
        self.assertTrue(any("450-word budget" in e for e in self.errors()))

    def test_overview_graphic_limit(self):
        p = self.root / "README.md"
        with p.open("a", encoding="utf-8") as f:
            f.write("\n<picture></picture>" * 4)
        self.assertTrue(any("too many graphic blocks" in e for e in self.errors()))

    def test_missing_activity_link(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[Activity](ACTIVITY.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing activity or case studies link" in e for e in self.errors()))

    def test_ecosystem_missing_overview_link(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[Ecosystem](ECOSYSTEM.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing ecosystem link" in e for e in self.errors()))

    def test_ecosystem_missing_project(self):
        p = self.root / "ECOSYSTEM.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[TESSERA](https://github.com/TalonSQU/TESSERA)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing ecosystem project link" in e for e in self.errors()))

    def test_ecosystem_extra_dependency(self):
        p = self.root / "ECOSYSTEM.md"
        p.write_text(p.read_text(encoding="utf-8").replace("    C --> I", "    C --> I\n    H --> I"),
                     encoding="utf-8")
        self.assertTrue(any("unexpected ecosystem grouping" in e for e in self.errors()))

    def test_ecosystem_mislabeled_project(self):
        p = self.root / "ECOSYSTEM.en.md"
        p.write_text(p.read_text(encoding="utf-8").replace('D["TESSERA"]', 'D["ScopeAnchor"]'),
                     encoding="utf-8")
        self.assertTrue(any("unexpected ecosystem labels" in e for e in self.errors()))

    def test_ecosystem_labeled_dependency(self):
        p = self.root / "ECOSYSTEM.md"
        p.write_text(p.read_text(encoding="utf-8").replace("B --> D", "B -->|runtime| D"),
                     encoding="utf-8")
        self.assertTrue(any("unsupported ecosystem graph syntax" in e for e in self.errors()))

    def test_ecosystem_missing_return(self):
        p = self.root / "ECOSYSTEM.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[CASES](CASES.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing ecosystem return navigation" in e for e in self.errors()))

    def test_showcase_missing_link(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[Demos](SHOWCASE.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing showcase link" in e for e in self.errors()))

    def test_showcase_missing_source(self):
        p = self.root / "SHOWCASE.md"
        url = sorted(SHOWCASE_SOURCES)[0]
        p.write_text(p.read_text(encoding="utf-8").replace(f"[Evidence]({url})", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing showcase primary source" in e for e in self.errors()))

    def test_showcase_bad_alt(self):
        p = self.root / "SHOWCASE.md"
        p.write_text(p.read_text(encoding="utf-8").replace('alt="Screenshot"', 'alt=""'),
                     encoding="utf-8")
        self.assertTrue(any("showcase image or text alternative" in e for e in self.errors()))

    def test_showcase_missing_image(self):
        p = self.root / "SHOWCASE.en.md"
        lines = p.read_text(encoding="utf-8").splitlines()
        p.write_text("\n".join(line for line in lines if "create-desktop.png" not in line) + "\n",
                     encoding="utf-8")
        self.assertTrue(any("missing, duplicate or reordered showcase images" in e for e in self.errors()))

    def test_showcase_exact_allowlist(self):
        url = next(iter(SHOWCASE_IMAGES))
        self.assertTrue(safe_external(url))
        self.assertTrue(safe_external(PORTAL_URL))
        for bad in (url + "?raw=1", url + "#x", url.replace("create-desktop", "private"),
                    PORTAL_URL + "oasis/", "https://raw.githubusercontent.com/other/repo/main/x.png"):
            self.assertFalse(safe_external(bad))
        with self.assertRaises(URLError):
            SafeRedirect().redirect_request(Request(url), None, 302, "", {}, url)

    def test_showcase_outside_page(self):
        p = self.root / "README.md"
        with p.open("a", encoding="utf-8") as f:
            f.write(f"\n[Portal]({PORTAL_URL})\n")
        self.assertTrue(any("showcase URL outside showcase page" in e for e in self.errors()))

    def test_showcase_png_exact_blob(self):
        url = next(iter(SHOWCASE_IMAGES))
        content = b"\x89PNG\r\n\x1a\n" + b"\0\0\0\rIHDR" + b"\0\0\0\x01" * 2
        digest = hashlib.sha1(b"blob " + str(len(content)).encode() + b"\0" + content,
                             usedforsecurity=False).hexdigest()
        with patch.dict(SHOWCASE_IMAGES, {url: (digest, len(content), 1, 1, 1)}):
            verify_showcase_image(url, content)
            for bad in (content[:-1], content[:15] + b"X" + content[16:]):
                with self.assertRaises(ValueError):
                    verify_showcase_image(url, bad)
            with patch.dict(SHOWCASE_IMAGES, {url: ("0"*40, len(content), 1, 1, 1)}):
                with self.assertRaisesRegex(ValueError, "Git blob mismatch"):
                    verify_showcase_image(url, content)

    def test_identity_missing_document(self):
        (self.root / "IDENTITY.en.md").unlink()
        self.assertTrue(any("missing required documents" in e for e in self.errors()))

    def test_identity_missing_portfolio_link(self):
        p = self.root / "PORTFOLIO.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[Identity](IDENTITY.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing project identity standard link" in e for e in self.errors()))

    def test_identity_missing_return(self):
        p = self.root / "IDENTITY.en.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[Visual system](assets/README.en.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing identity return navigation" in e for e in self.errors()))

    def test_research_missing_document(self):
        (self.root / "RESEARCH.en.md").unlink()
        self.assertTrue(any("missing required documents" in e for e in self.errors()))

    def test_research_missing_portfolio_link(self):
        p = self.root / "PORTFOLIO.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[Research](RESEARCH.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing research link" in e for e in self.errors()))

    def test_research_missing_return(self):
        p = self.root / "RESEARCH.en.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[Cases](CASES.en.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing research return navigation" in e for e in self.errors()))

    def test_business_contact_exact_url_and_scope(self):
        self.assertTrue(safe_external(CONTACT_URL))
        for bad in (CONTACT_URL + "/", CONTACT_URL + "?x=1", CONTACT_URL + "#x",
                    "https://vk.ru/talonsqu", "https://vk.com/talonsqu_dev",
                    "https://vk.ru.evil.example/talonsqu_dev"):
            self.assertFalse(safe_external(bad))
        for source, target in ((CONTACT_URL, "https://github.com/TalonSQU"),
                               ("https://github.com/TalonSQU", CONTACT_URL)):
            with self.assertRaises(URLError):
                SafeRedirect().redirect_request(Request(source), None, 302, "", {}, target)
        p = self.root / "CASES.md"
        original = p.read_text(encoding="utf-8")
        for changed in (original.replace(CONTACT_URL, "https://vk.ru/talonsqu"),
                        original + f"\n[Duplicate]({CONTACT_URL})\n",
                        original.replace(CONTACT_LABELS["ru"], "Other")):
            p.write_text(changed, encoding="utf-8")
            self.assertTrue(any("CASES.md" in error for error in self.errors()))
        p.write_text(original, encoding="utf-8")
        with (self.root / "RESEARCH.md").open("a", encoding="utf-8") as f:
            f.write(f"\n[Contact]({CONTACT_URL})\n")
        self.assertTrue(any("business contact outside allowed pages" in error for error in self.errors()))

    def test_business_contact_observation_preserves_existing_gate(self):
        urls = {WEBSITE_URL, CONTACT_URL, PORTAL_URL}
        with (patch("sys.argv", ["check_profile.py", "--external-before-deploy"]),
              patch("check_profile.validate", return_value=([], urls, 0, 0)),
              patch("check_profile.check_external", side_effect=[["UNVERIFIED contact"], ["BROKEN old link"]]) as check):
            self.assertEqual(main(), 1)
            self.assertEqual([call.args[0] for call in check.call_args_list],
                             [{CONTACT_URL}, {PORTAL_URL}])
        with (patch("sys.argv", ["check_profile.py", "--external"]),
              patch("check_profile.validate", return_value=([], urls, 0, 0)),
              patch("check_profile.check_external", return_value=["UNVERIFIED contact"]) as check):
            self.assertEqual(main(), 1)
            check.assert_called_once_with(urls)

    def test_public_website_exact_url(self):
        self.assertTrue(safe_external(WEBSITE_URL))
        for bad in (WEBSITE_URL + "x", WEBSITE_URL + "?x=1",
                    "https://talonsqu.github.io/", "https://other.github.io/TalonSQU/"):
            self.assertFalse(safe_external(bad))

    def test_predeployment_external_check_defers_only_own_website(self):
        urls = {WEBSITE_URL, PORTAL_URL, "https://github.com/TalonSQU"}
        for mode, expected in (("--external-before-deploy", urls - {WEBSITE_URL}),
                               ("--external", urls)):
            with self.subTest(mode=mode), patch("sys.argv", ["check_profile.py", mode]), \
                    patch("check_profile.validate", return_value=([], urls, 0, 0)), \
                    patch("check_profile.check_external", return_value=[]) as check:
                self.assertEqual(main(), 0)
                check.assert_called_once_with(expected)

    def test_public_website_missing(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace(f"[Website]({WEBSITE_URL})", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing public website link" in e for e in self.errors()))

    def test_public_website_outside_scope(self):
        p = self.root / "CASES.md"
        with p.open("a", encoding="utf-8") as f:
            f.write(f"\n[Website]({WEBSITE_URL})\n")
        self.assertTrue(any("website URL outside allowed pages" in e for e in self.errors()))


if __name__ == "__main__":
    unittest.main()
