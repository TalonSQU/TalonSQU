import json
import io
from email.message import Message
import shutil
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from urllib.error import HTTPError, URLError
from xml.etree import ElementTree as ET

import build_website as site
import public_stats as projects
import release_activity as releases

SHA = "a" * 40


class WebsiteTests(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads((site.ROOT / projects.SNAPSHOT).read_text(encoding="utf-8"))
        self.activity = json.loads((site.ROOT / releases.SNAPSHOT).read_text(encoding="utf-8"))

    def test_public_canonical_homepage_verification(self):
        outputs = site.assemble(site.ROOT, SHA)
        expected = {site.PUBLIC + name: data for name, data in outputs.items()}
        expected[site.PUBLIC] = outputs["index.html"]
        retired = {site.PUBLIC + path for path in site.RETIRED_PATHS}

        class Response(io.BytesIO):
            def __init__(self, data, mime, status=200):
                super().__init__(data)
                self.status = status
                self.headers = Message()
                self.headers["Content-Type"] = mime

        def response(req, timeout):
            url = req.full_url
            self.assertEqual(timeout, 10)
            if url in retired:
                raise HTTPError(url, 404, "Not Found", Message(), io.BytesIO())
            mime = ("text/html; charset=utf-8" if url == site.PUBLIC or url.endswith(".html")
                    else "image/svg+xml" if url.endswith(".svg")
                    else "application/pdf" if url.endswith(".pdf")
                    else "image/png" if url.endswith(".png")
                    else "application/xml" if url.endswith(".xml") else "application/octet-stream")
            return Response(expected[url], mime)

        with patch.object(site, "build_opener") as opener, patch("builtins.print") as printed:
            opener.return_value.open.side_effect = response
            site.verify_public(site.ROOT, SHA)
            printed.assert_any_call("Public sitemap: HTTP 200; exact bytes; MIME=application/xml; observation only")
            urls = [c.args[0].full_url for c in opener.return_value.open.call_args_list]
            self.assertEqual(len(urls), 24)
            self.assertEqual(set(urls), set(expected) | retired)

        for fault in ("bytes", "extra", "mime", "status", "unavailable"):
            def faulty(req, timeout):
                if req.full_url != site.PUBLIC:
                    return response(req, timeout)
                if fault == "unavailable":
                    raise OSError("unavailable")
                return Response(
                    b"wrong" if fault == "bytes" else outputs["index.html"] + b"x"
                    if fault == "extra" else outputs["index.html"],
                    "text/plain" if fault == "mime" else "text/html",
                    302 if fault == "status" else 200)
            with self.subTest(fault=fault), patch.object(site, "build_opener") as opener, \
                    patch.object(site.time, "sleep") as sleep:
                opener.return_value.open.side_effect = faulty
                with self.assertRaises((ValueError, OSError)):
                    site.verify_public(site.ROOT, SHA)
                self.assertEqual(sum(c.args[0].full_url == site.PUBLIC
                                     for c in opener.return_value.open.call_args_list), 6)
                self.assertEqual(sleep.call_count, 5)

    def test_credential_pdf(self):
        outputs = site.assemble(site.ROOT, SHA)
        data = outputs[site.CREDENTIAL_PATH]
        self.assertEqual(site.validate_credential(data), data)
        for invalid in (b"", data[:-1], data[:-1] + bytes([data[-1] ^ 1])):
            with self.assertRaisesRegex(ValueError, "invalid credential PDF"):
                site.validate_credential(invalid)
        for lang in ("ru", "en"):
            page = site.render(lang, self.rows, self.activity)
            self.assertEqual(page.count(f'href="{site.CREDENTIAL_PATH}"'), 1)
            site.validate_page(page, lang)

    def test_sitemap_mime_category(self):
        for header, expected in ((None, "MISSING"), ("application/xml; charset=utf-8", "application/xml"),
                                 ("text/xml", "text/xml"), ("text/plain", "text/plain"),
                                 ("application/octet-stream", "application/octet-stream"),
                                 ("text/html", "text/html"), ("application/x-unexpected", "OTHER")):
            with self.subTest(header=header):
                headers = Message()
                if header is not None:
                    headers["Content-Type"] = header
                self.assertEqual(site.sitemap_mime_category(headers), expected)

    def test_retired_assets_require_explicit_absence(self):
        for status in (404, 410, 200, 302, 403, 429, 500, None):
            with self.subTest(status=status), patch.object(site, "build_opener") as factory:
                opener = factory.return_value
                def response(req, timeout):
                    self.assertEqual(timeout, 10)
                    self.assertEqual(req.get_header("Cache-control"), "no-cache")
                    if status is None:
                        raise URLError("unavailable")
                    if status == 200:
                        result = io.BytesIO(b"stale")
                        result.status = 200
                        return result
                    raise HTTPError(req.full_url, status, "test", Message(), io.BytesIO())
                opener.open.side_effect = response
                if status in (404, 410):
                    site.verify_retired(opener)
                    self.assertEqual([call.args[0].full_url for call in opener.open.call_args_list],
                                     [site.PUBLIC + path for path in site.RETIRED_PATHS])
                else:
                    with self.assertRaises((ValueError, OSError)):
                        site.verify_retired(opener)
                    self.assertEqual(opener.open.call_count, 1)

    def test_exact_deterministic_artifact(self):
        a = site.assemble(site.ROOT, SHA)
        b = site.assemble(site.ROOT, SHA)
        self.assertEqual(a, b)
        self.assertEqual(set(a), site.OUTPUTS)
        self.assertEqual(len(a), 19)
        self.assertFalse(any(any(slug in name for slug in ("flowparity-", "scopeanchor-")) for name in a))
        self.assertLessEqual(sum(map(len, a.values())), site.MAX_BYTES)
        manifest = json.loads(a["build.json"])
        self.assertEqual(manifest["source"], SHA)
        self.assertEqual(set(manifest["files"]), site.OUTPUTS - {"build.json"})
        self.assertTrue(all(site.hashlib.sha256(a[k]).hexdigest() == v
                            for k, v in manifest["files"].items()))

    def test_profile_wordmark_and_theme_references(self):
        ns = {"svg": "http://www.w3.org/2000/svg"}
        artifact = site.assemble(site.ROOT, SHA)
        for theme in ("dark", "light"):
            name = f"assets/talonsqu-{theme}.svg"
            with self.subTest(theme=theme):
                for payload in ((site.ROOT / name).read_bytes(), artifact[name]):
                    svg = ET.fromstring(payload)
                    self.assertEqual("".join(svg.find("svg:title", ns).itertext()), "TalonSQU")
                    self.assertEqual(["".join(node.itertext()) for node in
                                      svg.findall(".//svg:text", ns)], ["TalonSQU"])
                for doc in ("README.md", "README.en.md", "PORTFOLIO.md", "PORTFOLIO.en.md"):
                    self.assertIn(name, (site.ROOT / doc).read_text(encoding="utf-8"))
                for page in ("index.html", "en.html"):
                    self.assertIn(name.encode(), artifact[page])

    def test_languages_projects_and_links(self):
        for lang in ("ru", "en"):
            page = site.render(lang, self.rows, self.activity)
            parser = site.validate_page(page, lang)
            self.assertEqual(parser.lang, lang)
            self.assertEqual(page.count('<article class="project'), 4)
            self.assertNotIn(site.GITHUB + "/FlowParity", page)
            self.assertNotIn(site.GITHUB + "/ScopeAnchor", page)
            self.assertNotIn("assets/projects/scopeanchor-", page)
            self.assertNotIn("assets/projects/flowparity-", page)
            for row in site.status.check(site.ROOT):
                if row["name"] in projects.PROJECTS:
                    self.assertIn(f"{site.GITHUB}/{row['name']}/tree/{row['head']}", parser.urls)
                    self.assertIn(row["version"], page)
            self.assertIn('class="grid secondary-grid"', page)
            for name in projects.PROJECTS:
                self.assertIn(site.GITHUB + "/" + name, parser.urls)
            for name in ("PORTFOLIO", "CASES", "SHOWCASE", "ECOSYSTEM", "RESEARCH", "IDENTITY", "ACTIVITY"):
                self.assertIn(site.doc_url(name, lang), parser.urls)
            self.assertIn("en.html" if lang == "ru" else "index.html", parser.urls)

    def test_flagship_order_and_project_identity(self):
        expected = ("TESSERA", "21percent", "YAPLIX", "tinvest-devkit")
        self.assertEqual(set(expected), set(projects.PROJECTS))
        for lang, suffix in (("ru", ".md"), ("en", ".en.md")):
            page = site.render(lang, self.rows, self.activity)
            cards = page.split('<article class="project')[1:]
            self.assertEqual(len(cards), len(expected))
            for i, (card, name) in enumerate(zip(cards, expected)):
                self.assertEqual(card.startswith(' feature">'), i < 3)
                self.assertIn(f'<h3><a href="{site.GITHUB}/{name}">', card)
                self.assertIn(f'assets/projects/{site.SLUGS[name]}-dark.svg', card)
            for doc in ("README", "PORTFOLIO"):
                body = (site.ROOT / (doc + suffix)).read_text(encoding="utf-8")
                featured = body.split("\n## 01 / ", 1)[1].split("\n## 02 / ", 1)[0]
                for name in expected[:3]:
                    self.assertIn(f"https://github.com/TalonSQU/{name}", featured)
                self.assertNotIn("https://github.com/TalonSQU/tinvest-devkit", featured)
                positions = [featured.index(f"https://github.com/TalonSQU/{name}") for name in expected[:3]]
                self.assertEqual(positions, sorted(positions))
                other = body.split("\n## 02 / ", 1)[1].split("\n## 03 / ", 1)[0]
                positions = [other.index(f"https://github.com/TalonSQU/{name}") for name in expected[3:]]
                self.assertEqual(positions, sorted(positions))

    def test_google_site_verification_metadata(self):
        token = "3eRPXeufcc6al1MWBxl_pG3CPIm3uVNJnSIGvFX6GaE"
        tag = f'<meta name="google-site-verification" content="{token}" />'
        for lang in ("ru", "en"):
            page = site.render(lang, self.rows, self.activity)
            self.assertEqual(page.count(tag), 1)
            self.assertEqual(site.validate_page(page, lang).google_verifications, [token])
            for altered in (
                page.replace(tag, "", 1),
                page.replace(tag, tag + tag, 1),
                page.replace(tag, tag.replace(token, "wrong-value"), 1),
                page.replace(tag, "").replace("</body>", tag + "</body>", 1),
                page.replace(tag, tag.replace(" />", ' id="unexpected" />'), 1),
                page.replace(tag, tag.replace("google-site-verification", "GOOGLE-SITE-VERIFICATION"), 1),
            ):
                with self.subTest(lang=lang), self.assertRaises(ValueError):
                    site.validate_page(altered, lang)

    def test_bing_site_verification_metadata(self):
        token = "0413B7846DF9ED68F3E698463CB5F017"
        tag = f'<meta name="msvalidate.01" content="{token}" />'
        for lang in ("ru", "en"):
            page = site.render(lang, self.rows, self.activity)
            self.assertEqual(page.count(tag), 1)
            parser = site.validate_page(page, lang)
            self.assertEqual(parser.bing_verifications, [token])
            self.assertEqual(parser.google_verifications, [site.GOOGLE_SITE_VERIFICATION])
            for altered in (
                page.replace(tag, "", 1),
                page.replace(tag, tag + tag, 1),
                page.replace(tag, tag.replace(token, "wrong-value"), 1),
                page.replace(tag, "").replace("</body>", tag + "</body>", 1),
                page.replace(tag, tag.replace(" />", ' id="unexpected" />'), 1),
                page.replace(tag, tag.replace("msvalidate.01", "MSVALIDATE.01"), 1),
            ):
                with self.subTest(lang=lang), self.assertRaises(ValueError):
                    site.validate_page(altered, lang)

    def test_seo_metadata_and_sitemap(self):
        artifact = site.assemble(site.ROOT, SHA)
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        sitemap = ET.fromstring(artifact["sitemap.xml"])
        self.assertEqual([node.text for node in sitemap.findall("s:url/s:loc", ns)],
                         [site.PUBLIC, site.PUBLIC + "en.html"])
        for lang, name in (("ru", "index.html"), ("en", "en.html")):
            page = artifact[name].decode("utf-8")
            parser = site.validate_page(page, lang)
            self.assertEqual(parser.canonicals, [site.PAGE_URLS[lang]])
            self.assertEqual(dict(parser.alternates),
                             {"ru": site.PUBLIC, "en": site.PUBLIC + "en.html",
                              "x-default": site.PUBLIC})
            self.assertEqual(dict(parser.open_graph)["og:url"], site.PAGE_URLS[lang])
            self.assertEqual(dict(parser.open_graph)["og:description"], site.COPY[lang]["lead"])
            canonical = f'<link rel="canonical" href="{site.PAGE_URLS[lang]}">'
            alternate = f'<link rel="alternate" hreflang="ru" href="{site.PUBLIC}">'
            og = f'<meta property="og:url" content="{site.PAGE_URLS[lang]}">'
            for altered in (page.replace(canonical, "", 1),
                            page.replace(canonical, canonical + canonical, 1),
                            page.replace(alternate, alternate.replace(site.PUBLIC, "https://evil.example/"), 1),
                            page.replace(alternate, alternate.replace(site.PUBLIC, "index.html"), 1),
                            page.replace(alternate, "", 1),
                            page.replace(alternate, alternate.replace(' hreflang="ru"', ""), 1),
                            page.replace(alternate, alternate + alternate, 1),
                            page.replace(og, og.replace(site.PAGE_URLS[lang], "https://evil.example/"), 1),
                            page.replace(canonical, "", 1).replace("</head>", "</head>" + canonical, 1)):
                with self.subTest(lang=lang, altered=altered[:80]), self.assertRaises(ValueError):
                    site.validate_page(altered, lang)

    def test_content_security_policy_contract(self):
        for lang in ("ru", "en"):
            page = site.render(lang, self.rows, self.activity)
            policy = '''<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'">'''
            self.assertIn(policy, page)
            for altered in (
                page.replace(policy, "", 1),
                page.replace(policy, policy + policy, 1),
                page.replace("script-src 'self'", "script-src *", 1),
                page.replace(policy, "", 1).replace("</head>", policy + "</head>", 1),
                page.replace(policy, "", 1).replace("</body>", policy + "</body>", 1),
                page.replace("</head>", '<meta http-equiv="refresh" content="0;url=https://github.com/TalonSQU"></head>', 1),
                page.replace("</head>", '<style>body{display:none}</style></head>', 1),
            ):
                with self.subTest(lang=lang, altered=altered[:150]):
                    with self.assertRaises(ValueError):
                        site.validate_page(altered, lang)

    def test_social_preview(self):
        artifact = site.assemble(site.ROOT, SHA)
        data = artifact[site.SOCIAL_PATH]
        self.assertEqual(len(data), 6610)
        self.assertEqual(site.hashlib.sha256(data).hexdigest(),
                         "5aacdac9885f12e856c06a586b4bb7563eff8990ebaa14e023da3531c52bebd5")
        self.assertEqual((int.from_bytes(data[16:20], "big"),
                          int.from_bytes(data[20:24], "big")), (1200, 630))
        for bad in (b"", data[:-1], data[:16] + b"\x00" * 8 + data[24:],
                    data[:50] + bytes([data[50] ^ 1]) + data[51:]):
            with self.assertRaises(ValueError):
                site.validate_social_image(bad)
        for lang, name in (("ru", "index.html"), ("en", "en.html")):
            page = artifact[name].decode("utf-8")
            parser = site.validate_page(page, lang)
            self.assertEqual(dict(parser.open_graph)["og:image"], site.SOCIAL_URL)
            self.assertEqual(dict(parser.open_graph)["og:image:alt"], site.SOCIAL_ALT[lang])
            self.assertEqual(dict(parser.social_card)["twitter:card"], "summary_large_image")
            for altered in (page.replace(site.SOCIAL_URL, "https://evil.example/preview.png", 1),
                            page.replace('content="summary_large_image"', 'content="summary"', 1),
                            page.replace('property="og:image:alt"', 'property="og:wrong"', 1)):
                with self.assertRaises(ValueError):
                    site.validate_page(altered, lang)

    def test_structured_profile_data(self):
        artifact = site.assemble(site.ROOT, SHA)
        for lang, name in (("ru", "index.html"), ("en", "en.html")):
            page = artifact[name].decode("utf-8")
            parser = site.validate_page(page, lang)
            self.assertEqual(len(parser.schema_blocks), 1)
            data = json.loads(parser.schema_blocks[0])
            self.assertEqual(data, {
                "@context": "https://schema.org", "@type": "ProfilePage",
                "@id": site.PAGE_URLS[lang] + "#profile",
                "url": site.PAGE_URLS[lang], "inLanguage": lang,
                "name": "TalonSQU — " + site.COPY[lang]["title"],
                "description": site.COPY[lang]["lead"],
                "isPartOf": {"@type": "WebSite", "@id": site.PUBLIC + "#website",
                             "name": "TalonSQU", "url": site.PUBLIC},
                "mainEntity": {"@type": "Person", "@id": site.PUBLIC + "#person",
                               "name": "TalonSQU", "url": site.PUBLIC,
                               "sameAs": [site.GITHUB]},
            })
            block = '<script type="application/ld+json">' + parser.schema_blocks[0] + '</script>'
            self.assertIn(block, page)
            for altered in (
                    page.replace(block, "", 1),
                    page.replace(block, block + block, 1),
                    page.replace(block, '<script type="application/ld+json">{bad}</script>', 1),
                    page.replace(block, block.replace('"Person"', '"Organization"'), 1),
                    page.replace(block, block.replace('"sameAs"', '"unverified"'), 1),
                    page.replace(block, block.replace(site.GITHUB, "https://evil.example/"), 1),
                    page.replace(block, block.replace('"name":"TalonSQU"', '"email":"private@example.com","name":"TalonSQU"'), 1),
                    page.replace(block, block.replace('type="application/ld+json"', 'type="text/javascript"'), 1),
                    page.replace(block, block.replace('type="application/ld+json"', 'type="text/javascript" type="application/ld+json"'), 1),
                    page.replace(block, block.replace('type="application/ld+json"', 'type="application/ld+json" src="theme.js"'), 1),
                    page.replace(block, "", 1).replace("</head>", "</head>" + block, 1),
                    page.replace(block, block + '<script>alert(1)</script>', 1)):
                self.assertNotEqual(altered, page)
                with self.subTest(lang=lang), self.assertRaises(ValueError):
                    site.validate_page(altered, lang)

    def test_schema_serialization_escapes_html(self):
        payload = '</script><script>alert(1)</script>&'
        with patch.dict(site.COPY["en"], {"lead": payload}):
            encoded = site.schema_json("en")
            self.assertNotIn("<", encoded)
            self.assertNotIn(">", encoded)
            self.assertNotIn("&", encoded)
            self.assertEqual(json.loads(encoded)["description"], payload)

    def test_schema_utf8_size_and_roundtrip(self):
        for lang in ("ru", "en"):
            encoded = site.schema_json(lang)
            ascii_encoded = (json.dumps(site.profile_schema(lang), ensure_ascii=True,
                                        separators=(",", ":"), allow_nan=False)
                             .replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026"))
            self.assertEqual(json.loads(encoded), json.loads(ascii_encoded))
            self.assertLess(len(encoded.encode("utf-8")), len(ascii_encoded.encode("utf-8")))
            self.assertIn(site.COPY[lang]["title"].replace("&", r"\u0026"), encoded)
            self.assertFalse(any(c in encoded for c in "<>&"))

    def test_refreshed_snapshot_website_budget(self):
        # Exercise the same assembler used before the automatic snapshot commit.
        # All mutations are confined to a disposable candidate directory.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("data", "site", "assets", "credentials"):
                shutil.copytree(site.ROOT / name, root / name)
            for name in ("PORTFOLIO.md", "PORTFOLIO.en.md", "ACTIVITY.md", "ACTIVITY.en.md"):
                shutil.copyfile(site.ROOT / name, root / name)

            def candidate(tags):
                rows = releases.order([
                    {"project": "tinvest-devkit", "tag": tag,
                     "published_at": "2026-01-01T00:00:00Z", "prerelease": False}
                    for tag in tags])
                for name, value in releases.prepare(root, rows).items():
                    (root / name).write_text(value, encoding="utf-8")
                return site.assemble(root, SHA)

            self.assertEqual(len(candidate([f"v0.1.{i}" for i in range(releases.LIMIT)])), len(site.OUTPUTS))
            long_tags = [f"v{i}" + "a" * 78 + "/" + "b" * 80 + "/" + "c" * 80
                         for i in range(releases.LIMIT)]
            with self.assertRaisesRegex(ValueError, "page payload budget exceeded"):
                candidate(long_tags)

    def test_page_payload_budget_and_image_loading(self):
        artifact = site.assemble(site.ROOT, SHA)
        report = site.page_budget(artifact)
        self.assertEqual(len(report), 4)
        for row in report:
            self.assertEqual(row["critical_resources"], 5)
            self.assertEqual(row["full_resources"], 9)
            self.assertLessEqual(row["critical_bytes"], site.MAX_CRITICAL_BYTES)
            self.assertLessEqual(row["full_bytes"], site.MAX_PAGE_BYTES)
            self.assertEqual(row["full_bytes"] - row["critical_bytes"], sum(
                len(artifact[f"assets/{stem}-{row['theme']}.svg"])
                for stem in site.IMAGE_SIZES if stem != "talonsqu"))
        oversized = dict(artifact)
        oversized["style.css"] = b"x" * site.MAX_PAGE_BYTES
        with self.assertRaises(ValueError):
            site.page_budget(oversized)
        for lang, page_name in (("ru", "index.html"), ("en", "en.html")):
            page = artifact[page_name].decode("utf-8")
            parser = site.validate_page(page, lang)
            self.assertEqual(len(parser.images), 5)
            self.assertEqual(parser.images["talonsqu"]["fetchpriority"], "high")
            self.assertEqual(sum(img["loading"] == "lazy" for img in parser.images.values()), 4)
            for altered in (page.replace('width="1000"', 'width="1"', 1),
                            page.replace('loading="lazy"', 'loading="eager"', 1),
                            page.replace('height="112"', '', 1),
                            page.replace('fetchpriority="high"', 'fetchpriority="low"', 1)):
                self.assertNotEqual(altered, page)
                with self.assertRaises(ValueError):
                    site.validate_page(altered, lang)

    def test_explicit_local_favicon(self):
        artifact = site.assemble(site.ROOT, SHA)
        svg = ET.fromstring(artifact["favicon.svg"])
        self.assertEqual(svg.get("viewBox"), "0 0 64 64")
        self.assertEqual(svg.find("{http://www.w3.org/2000/svg}title").text, "TalonSQU")
        link = '<link rel="icon" type="image/svg+xml" href="favicon.svg" sizes="any">'
        for lang, name in (("ru", "index.html"), ("en", "en.html")):
            page = artifact[name].decode("utf-8")
            self.assertIn(link, page)
            self.assertEqual(site.validate_page(page, lang).icons, ["favicon.svg"])
            for altered in (page.replace(link, "", 1), page.replace(link, link + link, 1),
                            page.replace(link, link.replace("favicon.svg", "/favicon.ico"), 1)):
                with self.assertRaises(ValueError):
                    site.validate_page(altered, lang)

    def test_accessible_navigation(self):
        for lang in ("ru", "en"):
            page = site.render(lang, self.rows, self.activity)
            parser = site.validate_page(page, lang)
            self.assertTrue(parser.main_focus)
            labels = [site.COPY[lang]["evidence"] + ": " + name
                      for name in ("TESSERA", "21%", "YAPLIX", "tinvest-devkit")]
            self.assertEqual(parser.evidence_labels, labels)
            first, second = ('aria-label="' + label + '"' for label in labels[:2])
            swapped = page.replace(first, 'aria-label="temporary"', 1).replace(second, first, 1)
            swapped = swapped.replace('aria-label="temporary"', second, 1)
            for altered in (page.replace('tabindex="-1"', '', 1),
                            page.replace(first, '', 1), swapped):
                self.assertNotEqual(altered, page)
                with self.assertRaises(ValueError):
                    site.validate_page(altered, lang)

    def test_positioning_consistency(self):
        for lang, suffix in (("ru", ""), ("en", ".en")):
            lead = site.COPY[lang]["lead"]
            for name in ("README", "PORTFOLIO"):
                doc = (site.ROOT / (name + suffix + ".md")).read_text(encoding="utf-8")
                self.assertIn(lead, doc.splitlines())
            page = site.render(lang, self.rows, self.activity)
            self.assertIn('<p class="lead">' + site.e(lead) + '</p>', page)
            self.assertEqual(site.profile_schema(lang)["description"], lead)
            self.assertIn(f'<strong>{len(site.PAGE_URLS)}</strong><span>'
                          + site.COPY[lang]["metrics"][2] + '</span>', page)
            self.assertNotIn("Engineering directions", page)
            self.assertNotIn("Инженерных направлений", page)

    def test_case_study_entry_points(self):
        for lang, suffix, label in (("ru", "", "Решения и результаты"),
                                    ("en", ".en", "Solutions and results")):
            page = site.render(lang, self.rows, self.activity)
            hero = page.split('<div class="actions">', 1)[1].split("</div>", 1)[0]
            self.assertIn(site.anchor("#projects", site.COPY[lang]["primary"], "button"), hero)
            self.assertIn(site.anchor(site.doc_url("CASES", lang), label, "button"), hero)
            self.assertIn(site.contact_anchor(lang), hero)
            self.assertIn(site.anchor(site.GITHUB, site.COPY[lang]["profile_cta"]), page.split("<footer>", 1)[1])
            for name in ("README", "PORTFOLIO"):
                doc = (site.ROOT / (name + suffix + ".md")).read_text(encoding="utf-8")
                self.assertIn(f"[{label}](CASES{suffix}.md)", doc)

    def test_business_contact_contract(self):
        for lang in ("ru", "en"):
            page = site.render(lang, self.rows, self.activity)
            anchor = site.contact_anchor(lang)
            self.assertIn(anchor, page)
            for changed in (page.replace(anchor, "", 1),
                            page.replace(anchor, anchor + anchor, 1),
                            page.replace(anchor, anchor.replace('referrerpolicy="no-referrer"', 'target="_blank"'), 1),
                            page.replace(anchor, anchor.replace("vk.ru/talonsqu_dev", "vk.ru/talonsqu"), 1),
                            page.replace(anchor, anchor.replace(site.check_profile.CONTACT_LABELS[lang], "Click"), 1)):
                with self.subTest(lang=lang), self.assertRaises(ValueError):
                    site.validate_page(changed, lang)

    def test_changed_data_and_prerelease(self):
        rows = [dict(row) for row in self.rows]
        rows[0]["last_push_utc"] = "2026-01-02"
        feed = [{"project": "YAPLIX", "tag": "v0.0.9", "published_at": "2026-01-02T00:00:00Z",
                 "prerelease": True}]
        page = site.render("en", rows, feed)
        self.assertIn("2026-01-02", page)
        self.assertIn("YAPLIX v0.0.9", page)
        self.assertIn("Prerelease", page)
        self.assertNotIn("21percent v0.1.0", page)

    def test_invalid_snapshot_and_source(self):
        rows = [dict(row) for row in self.rows]
        rows[0]["name"] = "private"
        with self.assertRaises(ValueError):
            site.render("en", rows, self.activity)
        with self.assertRaises(ValueError):
            site.assemble(site.ROOT, "main")

    def test_reject_unsafe_links_and_missing_alt(self):
        page = site.render("en", self.rows, self.activity)
        for altered in (page.replace('href="#projects"', 'href="#absent"', 1),
                        page.replace('href="style.css"', 'href="../private.css"', 1),
                        page.replace('src="theme.js"', 'src="https://evil.example/x.js"', 1),
                        page.replace('alt="TalonSQU — Engineering portfolio"', 'alt=""', 1)):
            with self.subTest(altered=altered[:60]), self.assertRaises(ValueError):
                site.validate_page(altered, "en")

    def test_output_is_new_and_outside_repo(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "preview"
            built = site.build(site.ROOT, path, SHA)
            self.assertEqual({p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()},
                             site.OUTPUTS)
            self.assertTrue(all((path / name).read_bytes() == data for name, data in built.items()))
            with self.assertRaises(ValueError):
                site.build(site.ROOT, path, SHA)
            with self.assertRaises(ValueError):
                site.build(site.ROOT, site.ROOT / "should-not-exist", SHA)


if __name__ == "__main__":
    unittest.main()
