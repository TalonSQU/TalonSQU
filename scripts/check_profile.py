"""Read-only checks for the profile's Markdown/HTML/SVG conventions."""
import argparse
import hashlib
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import (HTTPRedirectHandler, ProxyHandler, Request,
                            build_opener)
from urllib.error import HTTPError, URLError

MD_LINK = re.compile(r'\[[^\]\n]+\]\(([^)\s]+)\)')
HTML_LINK = re.compile(r'\b(?:href|src|srcset)="([^"]+)"')
HEADING = re.compile(r'^(#{1,6})\s+', re.M)
TOP_HEADING = re.compile(r'^# ([^\n]+)$', re.M)
SECTION_HEADING = re.compile(r'^## (0[1-5]) / ([^\n]+)$', re.M)
HOSTS = {"github.com", "docs.github.com"}
OVERVIEWS = {"README.md": "PORTFOLIO.md", "README.en.md": "PORTFOLIO.en.md"}
PORTFOLIOS = set(OVERVIEWS) | set(OVERVIEWS.values())
SHOWCASE_PAGES = {"SHOWCASE.md", "SHOWCASE.en.md"}
PORTAL_URL = "https://talonsqu.github.io/21percent/"
WEBSITE_URL = "https://talonsqu.github.io/TalonSQU/"
WEBSITE_LINK_PAGES = {"README.md", "README.en.md", "WEBSITE.md", "WEBSITE.en.md"}
CONTACT_URL = "https://vk.ru/talonsqu_dev"
CONTACT_LABELS = {"ru": "Обсудить проект в ВК", "en": "Discuss a project on VK"}
CONTACT_PAGES = PORTFOLIOS | {"CASES.md", "CASES.en.md"}
SHOWCASE_IMAGES = {
    "https://raw.githubusercontent.com/TalonSQU/YAPLIX/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/docs/images/create-desktop.png":
        ("f10f03c4db39bb89f2a4be8a030ddf6d336f11dd", 123098, 1440, 1000, 800),
    "https://raw.githubusercontent.com/TalonSQU/YAPLIX/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/docs/images/gameplay-desktop.png":
        ("74024f0d0936164a48c1ecfb9b2325bde440b226", 102652, 1440, 1000, 800),
    "https://raw.githubusercontent.com/TalonSQU/YAPLIX/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/docs/images/library-mobile-390.png":
        ("f959fdb25926c622e8187fdf5ef0d390c2b4b911", 89183, 390, 844, 390),
}
SHOWCASE_EXTERNAL = set(SHOWCASE_IMAGES) | {PORTAL_URL}
SHOWCASE_SOURCES = {
    "https://github.com/TalonSQU/TESSERA/blob/6ca0673fe7929b58ee33fdb2b2502db8169edf66/CATALOG.json",
    "https://github.com/TalonSQU/YAPLIX/blob/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/README.md",
    "https://github.com/TalonSQU/tinvest-devkit/blob/61ceddfcadca58aa9cd246694efac42b4b000ee7/examples/accounts.py",
    "https://github.com/TalonSQU/TESSERA/blob/1e0c2f5b2f8be987b98b044127e22d3939e3930c/skills/repository-workflow/examples/complete-task.md",
    "https://github.com/TalonSQU/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/skills/flow-parity/tests/demo-spec.md",
    "https://github.com/TalonSQU/21percent/blob/182766ffb346aeffff685908f0f3b3fa1dbea5a7/docs/RELEASE_010.md",
}


def links(text):
    return MD_LINK.findall(text) + HTML_LINK.findall(text)


def pair(path):
    if path.name.endswith(".en.md"):
        return path.with_name(path.name[:-6] + ".md")
    return path.with_name(path.stem + ".en.md")


def canonical(path):
    return path.replace(".en.md", ".md")


def safe_external(url):
    p = urlsplit(url)
    # The former standalone project is no longer an active public source.
    if p.netloc == "github.com" and p.path.lower().rstrip("/").split("/")[:3] in (["", "talonsqu", "flowparity"], ["", "talonsqu", "scopeanchor"]):
        return False
    return (url in SHOWCASE_EXTERNAL or url in {WEBSITE_URL, CONTACT_URL} or
            (p.scheme == "https" and p.netloc in HOSTS
             and not p.query and not p.fragment))


def heading_slug(title):
    """GitHub heading slugs for this profile's plain numbered headings."""
    if not re.fullmatch(r'[\w /-]+', title):
        raise ValueError("unsupported navigation heading")
    return title.lower().replace(" ", "-").replace("/", "")


def navigation_targets(text):
    """Map real Markdown headings to language-neutral section identities."""
    top = TOP_HEADING.findall(text)
    sections = SECTION_HEADING.findall(text)
    if len(top) != 1 or [n for n, _ in sections] != ["01", "02", "03", "04", "05"]:
        raise ValueError("missing, duplicate or reordered navigation heading")
    slugs = [heading_slug(f"{number} / {title}") for number, title in sections]
    slugs.append(heading_slug(top[0]))
    if len(slugs) != len(set(slugs)):
        raise ValueError("duplicate navigation heading slug")
    return dict(zip(("#" + slug for slug in slugs),
                    ("#section-01", "#section-02", "#section-03",
                     "#section-04", "#section-05", "#top")))


def validate_case_navigation(text):
    """Check native headings and stable bilingual case identities, without broadening URL policy."""
    top = TOP_HEADING.findall(text)
    headings = re.findall(r"^## ([^\n]+)$", text, re.M)
    expected = ("TESSERA", "21%", "YAPLIX", "tinvest-devkit", "TalonSQU")
    if len(top) != 1 or tuple(h.partition(" — ")[0] for h in headings) != expected:
        raise ValueError("missing, duplicate or reordered case heading")
    if any(not h.partition(" — ")[2] for h in headings):
        raise ValueError("missing case heading description")
    slugs = [heading_slug(h.replace("—", "").replace("%", "")) for h in headings]
    slugs.append(heading_slug(top[0]))
    if len(slugs) != len(set(slugs)):
        raise ValueError("duplicate case heading slug")
    targets = dict(zip(("#" + slug for slug in slugs),
                       tuple("#case-" + case for case in expected) + ("#case-top",)))
    fragments = [link for link in links(text) if link.startswith("#")]
    if [fragment_target(targets, link) for link in fragments] != list(targets.values()):
        raise ValueError("case index must link to five cases in order and return to top")
    return targets


def fragment_target(targets, link):
    if link not in targets:
        raise ValueError("missing navigation heading")
    return targets[link]


def validate_navigation(text):
    if re.search(r'<a\s+name=["\']portfolio-', text, re.I):
        raise ValueError("legacy navigation anchor")
    targets = navigation_targets(text)
    fragments = [link for link in links(text) if link.startswith("#")]
    mapped = [fragment_target(targets, link) for link in fragments]
    if mapped != list(targets.values()):
        raise ValueError("navigation must link to five sections in order and return to top")
    return targets


def validate_portfolio_page(text, name):
    """Keep the landing pages compact and the detailed pages reachable."""
    levels = [len(h) for h in HEADING.findall(text)]
    if not levels or levels[0] != 1 or any(b > a + 1 for a, b in zip(levels, levels[1:])):
        raise ValueError("skipped heading level")
    suffix = ".en.md" if name.endswith(".en.md") else ".md"
    if not all(page + suffix in links(text) for page in ("ACTIVITY", "CASES")):
        raise ValueError("missing activity or case studies link")
    if "ECOSYSTEM" + suffix not in links(text):
        raise ValueError("missing ecosystem link")
    if name in OVERVIEWS:
        if OVERVIEWS[name] not in links(text):
            raise ValueError("missing full portfolio link")
        if "<!-- public-stats:" in text or "<table>" in text or graph(text):
            raise ValueError("long-form content belongs in full portfolio")
        if len(re.findall(r'<picture>[\s\S]*?</picture>', text)) > 4:
            raise ValueError("overview has too many graphic blocks")
        visible = re.sub(r"<[^>]*>", " ", text)
        visible = re.sub(r"https?://[^\s)]+", "", visible)
        if len(re.findall(r"\b\w+(?:[-']\w+)*\b", visible)) > 450:
            raise ValueError("overview exceeds 450-word budget")
    else:
        overview = next(k for k, v in OVERVIEWS.items() if v == name)
        if overview not in links(text):
            raise ValueError("missing overview return link")


def internal(root, document, link):
    p = urlsplit(link)
    if p.scheme or p.netloc or p.query or p.fragment or not p.path:
        raise ValueError("unsupported internal link")
    target = (document.parent / unquote(p.path)).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise ValueError("missing or out-of-scope file")
    return target.relative_to(root).as_posix()


def graph(text):
    result = []
    for block in re.findall(r'(?m)^' + "\x60"*3 + r'mermaid\n([\s\S]*?)\n' + "\x60"*3, text):
        nodes = re.findall(r'^\s*([A-Z])[\[{]"', block, re.M)
        edges = re.findall(r'^\s*([A-Z])\s+-->(?:\|[^|\n]+\|)?\s+([A-Z])\s*$', block, re.M)
        if not nodes or len(nodes) != len(set(nodes)) or not edges:
            raise ValueError("unsupported Mermaid graph")
        if any(a not in nodes or b not in nodes for a, b in edges):
            raise ValueError("unknown Mermaid node")
        result.append((nodes, edges))
    return result


def validate_ecosystem(body, name):
    """Check the fixed thematic tree, not hypothetical project dependencies."""
    expected_nodes = list("ABCDGHI")
    expected_edges = [("A", "B"), ("A", "C"), ("B", "D"),
                      ("C", "G"), ("C", "H"), ("C", "I")]
    if graph(body) != [(expected_nodes, expected_edges)]:
        raise ValueError("unexpected ecosystem grouping")
    block = re.findall(r'(?m)^' + "\x60"*3 + r'mermaid\n([\s\S]*?)\n' + "\x60"*3, body)[0]
    labels = dict(re.findall(r'^\s*([A-I])\["([^"\n]+)"\]\s*$', block, re.M))
    en = name.endswith(".en.md")
    expected = dict(zip(expected_nodes, ("TalonSQU",
                    "Engineering tools" if en else "Инструменты разработки",
                    "Applied projects" if en else "Прикладные проекты",
                    "TESSERA", "YAPLIX",
                    "tinvest-devkit", "21%")))
    if labels != expected:
        raise ValueError("unexpected ecosystem labels")
    # Reject extra Mermaid syntax (including labeled dependencies or click directives).
    lines = ["graph TD"] + [f'    {node}["{expected[node]}"]' for node in expected_nodes]
    lines += [f"    {a} --> {b}" for a, b in expected_edges]
    if block != "\n".join(lines):
        raise ValueError("unsupported ecosystem graph syntax")
    from public_stats import OWNER, PROJECTS
    project_links = {f"https://github.com/{OWNER}/{p}" for p in PROJECTS}
    if not project_links <= set(links(body)):
        raise ValueError("missing ecosystem project link")
    suffix = ".en.md" if en else ".md"
    if not all(p + suffix in links(body) for p in ("README", "PORTFOLIO", "ACTIVITY", "CASES")):
        raise ValueError("missing ecosystem return navigation")


def validate_showcase(body, name):
    """Only original pinned screenshots and public project examples."""
    tags = re.findall(r'<img\b[^>]*>', body, re.I)
    actual = []
    for tag in tags:
        match = re.fullmatch(r'<img src="([^"]+)" alt="([^"]+)" width="([0-9]+)">', tag)
        if not match:
            raise ValueError("invalid showcase image or text alternative")
        url, alt, width = match.groups()
        if url not in SHOWCASE_IMAGES or not alt.strip() or int(width) != SHOWCASE_IMAGES[url][4]:
            raise ValueError("unapproved showcase image or dimensions")
        actual.append(url)
    if actual != list(SHOWCASE_IMAGES):
        raise ValueError("missing, duplicate or reordered showcase images")
    targets = set(links(body))
    if not SHOWCASE_SOURCES | {PORTAL_URL} <= targets:
        raise ValueError("missing showcase primary source")
    suffix = ".en.md" if name.endswith(".en.md") else ".md"
    if not all(p + suffix in targets for p in ("README", "PORTFOLIO", "ACTIVITY", "CASES", "ECOSYSTEM")):
        raise ValueError("missing showcase return navigation")


def verify_showcase_image(url, content):
    """Verify exact Git blob identity, bytes and PNG dimensions."""
    expected, size, width, height, _ = SHOWCASE_IMAGES[url]
    if (len(content) != size or content[:8] != b"\x89PNG\r\n\x1a\n"
            or content[12:16] != b"IHDR"
            or int.from_bytes(content[16:20], "big") != width
            or int.from_bytes(content[20:24], "big") != height):
        raise ValueError("showcase PNG size or header mismatch")
    git_blob = b"blob " + str(size).encode("ascii") + b"\0" + content
    if hashlib.sha1(git_blob, usedforsecurity=False).hexdigest() != expected:
        raise ValueError("showcase PNG Git blob mismatch")


def svg_check(path):
    svg = ET.parse(path).getroot()
    if svg.tag != "{http://www.w3.org/2000/svg}svg" or not svg.get("viewBox"):
        raise ValueError("missing SVG namespace or viewBox")
    ids = set()
    references = []
    for node in svg.iter():
        tag = node.tag.rsplit("}", 1)[-1]
        if tag in {"script", "foreignObject", "image", "style", "animate", "set"}:
            raise ValueError("unsupported active SVG element")
        if node.get("id"):
            if node.get("id") in ids:
                raise ValueError("duplicate SVG id")
            ids.add(node.get("id"))
        for key, value in node.attrib.items():
            name = key.rsplit("}", 1)[-1].lower()
            if name.startswith("on") or name in {"href", "src", "style"}:
                raise ValueError("active or external SVG attribute")
            for ref in re.findall(r'url\(([^)]+)\)', value):
                if not ref.startswith("#"):
                    raise ValueError("external SVG reference")
                references.append(ref[1:])
    if not set(references) <= ids:
        raise ValueError("unresolved SVG reference")


def validate(root):
    root = root.resolve()
    errors, external, referenced = [], set(), set()
    docs = sorted(p for p in root.rglob("*.md")
                  if not any(x.startswith(".") for x in p.relative_to(root).parts))
    required = PORTFOLIOS | {"AGENTS.md", "AGENTS.en.md",
                            "assets/README.md", "assets/README.en.md",
                            "ACTIVITY.md", "ACTIVITY.en.md", "CASES.md", "CASES.en.md",
                            "ECOSYSTEM.md", "ECOSYSTEM.en.md", "IDENTITY.md", "IDENTITY.en.md", "RESEARCH.md", "RESEARCH.en.md", "WEBSITE.md", "WEBSITE.en.md", "PROJECT-STATUS.md", "PROJECT-STATUS.en.md"} | SHOWCASE_PAGES
    if not required <= {p.relative_to(root).as_posix() for p in docs}:
        errors.append("missing required documents")
    texts, targets = {}, {}
    for doc in docs:
        try:
            if doc.is_symlink() or not doc.resolve().is_relative_to(root):
                raise ValueError("out-of-scope document")
            body = doc.read_text(encoding="utf-8")
            texts[doc] = body
            normalized = []
            fragments = {}
            if doc.relative_to(root).as_posix() in PORTFOLIOS:
                try:
                    fragments = validate_navigation(body)
                    validate_portfolio_page(body, doc.name)
                except ValueError as exc:
                    errors.append(f"{doc.relative_to(root)}: {exc}")
            if doc.relative_to(root).as_posix() in ("CASES.md", "CASES.en.md"):
                try:
                    fragments = validate_case_navigation(body)
                except ValueError as exc:
                    errors.append(f"{doc.relative_to(root)}: {exc}")
            if doc.relative_to(root).as_posix() in ("ECOSYSTEM.md", "ECOSYSTEM.en.md"):
                try:
                    validate_ecosystem(body, doc.name)
                except ValueError as exc:
                    errors.append(f"{doc.relative_to(root)}: {exc}")
            if doc.relative_to(root).as_posix() in ("ACTIVITY.md", "ACTIVITY.en.md", "CASES.md", "CASES.en.md"):
                suffix = ".en.md" if doc.name.endswith(".en.md") else ".md"
                if "ECOSYSTEM" + suffix not in links(body):
                    errors.append(f"{doc.relative_to(root)}: missing ecosystem link")
            if doc.relative_to(root).as_posix() in SHOWCASE_PAGES:
                try:
                    validate_showcase(body, doc.name)
                except ValueError as exc:
                    errors.append(f"{doc.relative_to(root)}: {exc}")
            if doc.relative_to(root).as_posix() in PORTFOLIOS | {"CASES.md", "CASES.en.md"}:
                suffix = ".en.md" if doc.name.endswith(".en.md") else ".md"
                if "SHOWCASE" + suffix not in links(body):
                    errors.append(f"{doc.relative_to(root)}: missing showcase link")
            if doc.relative_to(root).as_posix() in ("PORTFOLIO.md", "PORTFOLIO.en.md", "AGENTS.md", "AGENTS.en.md"):
                suffix = ".en.md" if doc.name.endswith(".en.md") else ".md"
                if "IDENTITY" + suffix not in links(body):
                    errors.append(f"{doc.relative_to(root)}: missing project identity standard link")
            if doc.relative_to(root).as_posix() in ("IDENTITY.md", "IDENTITY.en.md"):
                suffix = ".en.md" if doc.name.endswith(".en.md") else ".md"
                if not all(p in links(body) for p in ("PORTFOLIO" + suffix, "assets/README" + suffix)):
                    errors.append(f"{doc.relative_to(root)}: missing identity return navigation")
            if doc.relative_to(root).as_posix() in ("PORTFOLIO.md", "PORTFOLIO.en.md", "AGENTS.md", "AGENTS.en.md"):
                suffix = ".en.md" if doc.name.endswith(".en.md") else ".md"
                if "RESEARCH" + suffix not in links(body):
                    errors.append(f"{doc.relative_to(root)}: missing research link")
            if doc.relative_to(root).as_posix() in ("RESEARCH.md", "RESEARCH.en.md"):
                suffix = ".en.md" if doc.name.endswith(".en.md") else ".md"
                if not all(p + suffix in links(body) for p in ("PORTFOLIO", "CASES")):
                    errors.append(f"{doc.relative_to(root)}: missing research return navigation")
            if doc.relative_to(root).as_posix() in ("AGENTS.md", "AGENTS.en.md", "WEBSITE.md", "WEBSITE.en.md"):
                suffix = ".en.md" if doc.name.endswith(".en.md") else ".md"
                target = ("PORTFOLIO" if doc.name.startswith("WEBSITE") else "WEBSITE") + suffix
                if target not in links(body):
                    errors.append(f"{doc.relative_to(root)}: missing website documentation navigation")
            if doc.relative_to(root).as_posix() in WEBSITE_LINK_PAGES and WEBSITE_URL not in links(body):
                errors.append(f"{doc.relative_to(root)}: missing public website link")
            relative = doc.relative_to(root).as_posix()
            if relative in CONTACT_PAGES:
                label = CONTACT_LABELS["en" if doc.name.endswith(".en.md") else "ru"]
                if links(body).count(CONTACT_URL) != 1 or f"[{label}]({CONTACT_URL})" not in body:
                    errors.append(f"{relative}: missing or duplicate business contact")
            for link in links(body):
                try:
                    if link.startswith("#"):
                        normalized.append(fragment_target(fragments, link))
                    elif urlsplit(link).scheme:
                        if not safe_external(link):
                            raise ValueError("unsupported external URL")
                        if link in SHOWCASE_EXTERNAL and doc.relative_to(root).as_posix() not in SHOWCASE_PAGES:
                            raise ValueError("showcase URL outside showcase page")
                        if link == WEBSITE_URL and doc.relative_to(root).as_posix() not in WEBSITE_LINK_PAGES:
                            raise ValueError("website URL outside allowed pages")
                        if link == CONTACT_URL and relative not in CONTACT_PAGES:
                            raise ValueError("business contact outside allowed pages")
                        external.add(link)
                        normalized.append(link)
                    else:
                        target = internal(root, doc, link)
                        normalized.append(canonical(target))
                        referenced.add(target)
                except ValueError as exc:
                    errors.append(f"{doc.relative_to(root)}: {exc}: {link}")
            targets[doc] = normalized
            if pair(doc).name not in MD_LINK.findall("\n".join(body.splitlines()[:8])):
                errors.append(f"{doc.relative_to(root)}: missing language switch")
            graph(body)
        except (OSError, UnicodeError, ValueError) as exc:
            errors.append(f"{doc.relative_to(root)}: {exc}")
    for doc, body in texts.items():
        other = pair(doc)
        if other not in texts:
            errors.append(f"{doc.relative_to(root)}: missing language pair")
        elif not doc.name.endswith(".en.md"):
            if HEADING.findall(body) != HEADING.findall(texts[other]):
                errors.append(f"{doc.relative_to(root)}: heading structure differs")
            if targets[doc] != targets[other]:
                errors.append(f"{doc.relative_to(root)}: link targets differ")
            try:
                if graph(body) != graph(texts[other]):
                    errors.append(f"{doc.relative_to(root)}: Mermaid topology differs")
            except ValueError:
                pass  # reported during document validation
    assets = sorted((root / "assets").rglob("*.svg"))
    for path in assets:
        relative = path.relative_to(root).as_posix()
        try:
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                raise ValueError("out-of-scope asset")
            svg_check(path)
            if relative not in referenced:
                raise ValueError("unreferenced SVG")
            if path.stem.endswith(("-dark", "-light")):
                suffix = "-light" if path.stem.endswith("-dark") else "-dark"
                other = path.with_name(path.stem.rsplit("-", 1)[0] + suffix + ".svg")
                if other not in assets:
                    raise ValueError("missing theme counterpart")
        except (OSError, ET.ParseError, ValueError) as exc:
            errors.append(f"{relative}: {exc}")
    for name in sorted(PORTFOLIOS):
        doc = root / name
        if doc in texts:
            pictures = re.findall(r'<picture>([\s\S]*?)</picture>', texts[doc])
            if not pictures:
                errors.append(f"{name}: missing picture blocks")
            for picture in pictures:
                if not all(token in picture for token in (
                    "prefers-color-scheme: dark", "prefers-color-scheme: light",
                    'srcset=', 'alt="'
                )) or not re.search(r'alt="[^"]+"', picture):
                    errors.append(f"{name}: incomplete theme or text alternative")
    return errors, external, len(docs), len(assets)


class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if (req.full_url in SHOWCASE_EXTERNAL or newurl in SHOWCASE_EXTERNAL
                or WEBSITE_URL in (req.full_url, newurl)
                or CONTACT_URL in (req.full_url, newurl) or not safe_external(newurl)):
            raise URLError("redirect outside allowed public URLs")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check_external(urls):
    failures = []
    opener = build_opener(ProxyHandler({}), SafeRedirect())
    for url in sorted(urls):
        try:
            req = Request(url, headers={"User-Agent": "TalonSQU-profile-link-check"})
            with opener.open(req, timeout=8) as response:
                if not 200 <= response.status < 300:
                    raise URLError(f"HTTP {response.status}")
                if url in SHOWCASE_IMAGES:
                    verify_showcase_image(url, response.read(SHOWCASE_IMAGES[url][1] + 1))
            print(f"OK {url}")
        except HTTPError as exc:
            failures.append(f"{'BROKEN' if exc.code in (404, 410) else 'UNVERIFIED'} HTTP {exc.code}: {url}")
        except (OSError, URLError, ValueError) as exc:
            failures.append(f"UNVERIFIED {type(exc).__name__}: {url}")
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--external", action="store_true")
    parser.add_argument("--showcase-external", action="store_true")
    parser.add_argument("--external-before-deploy", action="store_true",
                        help="Check public links; defer own site and observe the business contact separately")
    args = parser.parse_args()
    errors, urls, docs, assets = validate(args.root)
    print(f"Documents: {docs}; SVG: {assets}; unique external URLs: {len(urls)}")
    if (args.external or args.showcase_external or args.external_before_deploy) and not errors:
        if args.external:
            targets = urls
        elif args.external_before_deploy:
            # Generated status links are checked against GitHub API during collection.
            # Excluding only generated-only URLs lets a removed repository disappear
            # from the next snapshot instead of blocking its own refresh.
            generated = {args.root / "PROJECT-STATUS.md", args.root / "PROJECT-STATUS.en.md"}
            generated_urls = {url for doc in generated if doc.is_file()
                              for url in links(doc.read_text(encoding="utf-8"))}
            manual_urls = {url for doc in args.root.rglob("*.md") if doc not in generated
                           and not any(part.startswith(".") for part in doc.relative_to(args.root).parts)
                           for url in links(doc.read_text(encoding="utf-8"))}
            targets = urls - {WEBSITE_URL, CONTACT_URL} - (generated_urls - manual_urls)
            print("Website HTTP check: DEFERRED to verify-website after deployment")
            if CONTACT_URL in urls:
                observations = check_external({CONTACT_URL})
                if observations:
                    for observation in observations:
                        print("Business contact observation (non-gating): " + observation)
                else:
                    print("Business contact HTTP response: OK (identity and messaging not tested)")
        else:
            targets = urls & SHOWCASE_EXTERNAL
        errors.extend(check_external(targets))
    elif not (args.external or args.showcase_external or args.external_before_deploy):
        print("External HTTP checks: NOT_RUN (use --external)")
    for error in errors:
        print(error, file=sys.stderr)
    print("FAIL" if errors else "PASS")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
