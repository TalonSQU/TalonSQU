"""Build the bilingual public website from validated repository snapshots, stdlib only."""
import argparse
import hashlib
import html
import json
import re
import time
from xml.etree import ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

import check_profile
import public_stats as projects
import release_activity as releases

ROOT = Path(__file__).resolve().parents[1]
GITHUB = "https://github.com/TalonSQU"
PROFILE = GITHUB + "/TalonSQU"
PUBLIC = "https://talonsqu.github.io/TalonSQU/"
PAGE_URLS = {"ru": PUBLIC, "en": PUBLIC + "en.html"}
# Owner-provided public HTML verification value for this URL-prefix property.
GOOGLE_SITE_VERIFICATION = "3eRPXeufcc6al1MWBxl_pG3CPIm3uVNJnSIGvFX6GaE"
BING_SITE_VERIFICATION = "0413B7846DF9ED68F3E698463CB5F017"
LANGUAGE_URLS = {**PAGE_URLS, "x-default": PUBLIC}
CREDENTIAL_PATH = "credentials/vk-education-devops-sre-2026.pdf"
CREDENTIAL_SIZE = 232_439
CREDENTIAL_SHA256 = "579c65c7f3d0e00b714c6a977e364ed9f999f081fe1ce58297ec303d03c43e87"
SOCIAL_PATH = "assets/social.png"
SOCIAL_URL = PUBLIC + SOCIAL_PATH
SOCIAL_SIZE = (1200, 630)
SOCIAL_SHA256 = "5aacdac9885f12e856c06a586b4bb7563eff8990ebaa14e023da3531c52bebd5"
SOCIAL_ALT = {"ru": "TalonSQU — инженерное портфолио, фирменная эмблема на тёмном фоне",
              "en": "TalonSQU — engineering portfolio, brand emblem on a dark background"}
DISPLAY_ORDER = ("TESSERA", "21percent", "YAPLIX", "tinvest-devkit")
SLUGS = dict(zip(projects.PROJECTS, ("tessera", "yaplix", "tinvest-devkit",
                                    "21percent")))
ASSETS = ("talonsqu-dark.svg", "talonsqu-light.svg") + tuple(
    f"projects/{slug}-{theme}.svg" for slug in SLUGS.values() for theme in ("dark", "light"))
OUTPUTS = {"index.html", "en.html", "style.css", "theme.js", "build.json", "sitemap.xml", "favicon.svg", SOCIAL_PATH, CREDENTIAL_PATH} | {
    "assets/" + name for name in ASSETS}
# Retired standalone project cards must not remain publicly served.
RETIRED_PATHS = ("assets/projects/flowparity-dark.svg", "assets/projects/flowparity-light.svg",
                 "assets/projects/scopeanchor-dark.svg", "assets/projects/scopeanchor-light.svg")
MAX_BYTES = 160_000 + CREDENTIAL_SIZE
MAX_PAGE_BYTES = 45_000
MAX_CRITICAL_BYTES = 32_000
IMAGE_SIZES = {"talonsqu": (1000, 240),
               **{"projects/" + slug: (440, 112) for slug in SLUGS.values()}}

# Public, already documented project descriptions; no dynamic claims from dates or languages.
COPY = {
    "ru": {
        "title": "AI-агенты и серверная разработка",
        "lead": "Разрабатываю AI-инструменты, серверные приложения и API-интеграции: автоматизирую повторяемые процессы, связываю сервисы и довожу изменения до проверяемого результата. В кейсах показываю решения, тесты и границы проверки.",
        "nav": ("Проекты", "Материалы", "Релизы"), "skip": "К содержанию",
        "language": "English", "light": "Светлая тема", "dark": "Тёмная тема",
        "primary": "Смотреть проекты", "secondary": "Решения и результаты", "profile_cta": "Профиль GitHub",
        "system": ("Algorithm First", "Проверяемая архитектура", "Доказательная приёмка"),
        "metrics": ("Публичных проектов", "Релизов в выборке", "Языковые версии"),
        "featured": "Флагманские проекты",
        "projects_intro": "Три направления работы: инструменты AI Engineering, прикладная разработка и безопасные интеграции. Каждый результат имеет источник и границы проверки.",
        "others": "Другие проекты", "evidence": "Доказательства", "repo": "Репозиторий",
        "language_label": "Язык GitHub", "push": "Последний push UTC", "unknown": "Не определён",
        "credential_title": "Профессиональное обучение",
        "credential_course": "DevOps/SRE-инженер",
        "credential_meta": "VK Education · 2026",
        "credential_link": "Открыть сертификат (PDF)",
        "docs_title": "Инженерная библиотека",
        "docs_intro": "Подробные материалы, исходные доказательства и методика — в публичном репозитории.",
        "docs": (("PORTFOLIO", "Полное портфолио", "Компетенции, архитектура и метаданные."),
                 ("CASES", "Инженерные кейсы", "Проблема, решение, результат и ограничения."),
                 ("SHOWCASE", "Демонстрации", "Реальные интерфейсы и исходные примеры."),
                 ("ECOSYSTEM", "Экосистема", "Тематическая карта самостоятельных проектов."),
                 ("RESEARCH", "Исследования", "Измерения, гипотезы и отрицательные результаты."),
                 ("IDENTITY", "Стандарт проектов", "README, визуальная система и чек-лист.")),
        "activity": "Публичные релизы", "activity_intro": "Последние записи из ограниченной выборки опубликованных GitHub Releases. Предварительные релизы отмечены отдельно.",
        "release": "Релиз", "pre": "Prerelease", "empty": "Нет релизов в текущей выборке.",
        "activity_link": "Подробная лента", "principles_title": "Инженерный подход",
        "principles": (("Algorithm First", "Детерминированные процедуры для повторяемых операций, ИИ — для сложных задач."),
                       ("Контролируемая область", "Явные критерии, небольшие проверяемые изменения и минимальные полномочия."),
                       ("Доказательность", "Точные источники, тесты, воспроизводимые сборки и честные ограничения.")),
        "note": "Снимки публичного GitHub API обновляются проверяемым CI. Язык и дата push — метаданные репозитория, не оценка личного вклада. Релиз не доказывает производственную готовность.",
        "source": "Исходники сайта", "top": "К началу",
        "projects": (
            ("TESSERA", "AI-agent infrastructure", "Agent Skills для аудита, микроверсий, Git/CI, очистки и функциональной приёмки.",
             "Каталог от 14.12.2026 включает семь навыков, в том числе FlowParity. ScopeAnchor интегрирован в Repository Workflow; автоматическая активация не проверена.",
             "/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/CATALOG.json"),
            ("YAPLIX", "AI game generation", "Командный проект генерации HTML5-игр, хранения версий и автономного экспорта.",
             "Документирована генерация через Ollama Cloud и отдельная проверка SQLite/HTML. Не все модели и устройства проверены.",
             "/YAPLIX/blob/main/docs/submission-verification.md"),
            ("tinvest-devkit", "Financial API tooling", "Read-only инструментарий T-Invest API: Decimal, account scope, ограниченная пагинация.",
             "CI для 61ceddf: тесты и wheel на Windows/Ubuntu; не проверка реального брокерского счёта.",
             "/tinvest-devkit/actions/runs/41541475722"),
            ("21%", "Educational platform", "SIGNAL ROOM и MAXIMUS: портал финансового клуба Школы 21 и облачный Telegram-бот.",
             "Опубликован v0.2.0: лента, Mini App, MATRIX и OASIS; ARENA и ZION в планах.", "/21percent/releases/tag/v0.2.0"))
    },
    "en": {
        "title": "AI agents & backend engineering",
        "lead": "I build AI tools, backend applications, and API integrations: automating repeatable processes, connecting services, and delivering verifiable changes. My case studies show the solutions, tests, and verification limits.",
        "nav": ("Projects", "Resources", "Releases"), "skip": "Skip to content",
        "language": "Русский", "light": "Light theme", "dark": "Dark theme",
        "primary": "Explore projects", "secondary": "Solutions and results", "profile_cta": "GitHub profile",
        "system": ("Algorithm First", "Verifiable architecture", "Evidence-based acceptance"),
        "metrics": ("Public projects", "Releases in sample", "Language versions"),
        "featured": "Featured projects",
        "projects_intro": "Three areas of work: AI engineering tools, applied development, and safe integrations. Each outcome has a source and verification boundaries.",
        "others": "Other projects", "evidence": "Evidence", "repo": "Repository",
        "language_label": "GitHub language", "push": "Last push UTC", "unknown": "Unclassified",
        "credential_title": "Professional education",
        "credential_course": "DevOps/SRE Engineer",
        "credential_meta": "VK Education · 2026",
        "credential_link": "View certificate (PDF)",
        "docs_title": "Engineering library",
        "docs_intro": "Detailed materials, primary evidence, and methodology in the public repository.",
        "docs": (("PORTFOLIO", "Full portfolio", "Competencies, architecture and metadata."),
                 ("CASES", "Case studies", "Problem, approach, outcome and limitations."),
                 ("SHOWCASE", "Demonstrations", "Actual interfaces and source examples."),
                 ("ECOSYSTEM", "Ecosystem", "Thematic map of independent projects."),
                 ("RESEARCH", "Research", "Measurements, hypotheses and negative results."),
                 ("IDENTITY", "Project standard", "README, visual identity and checklist.")),
        "activity": "Public releases", "activity_intro": "Recent records from a bounded sample of published GitHub Releases. Prereleases are labeled separately.",
        "release": "Release", "pre": "Prerelease", "empty": "No releases in the current sample.",
        "activity_link": "Detailed activity", "principles_title": "Engineering approach",
        "principles": (("Algorithm First", "Deterministic procedures for repeatable operations, AI for complex tasks."),
                       ("Controlled scope", "Explicit criteria, small verifiable changes and least privilege."),
                       ("Evidence", "Exact sources, tests, reproducible builds and honest limitations.")),
        "note": "Public GitHub API snapshots are refreshed by verified CI. Language and push date are repository metadata, not personal contribution ratings. A release does not establish production readiness.",
        "source": "Website source", "top": "Back to top",
        "projects": (
            ("TESSERA", "AI-agent infrastructure", "Agent Skills for auditing, microversions, Git/CI, cleanup and functional acceptance.",
             "The 14 December 2026 catalog includes seven skills, including FlowParity. ScopeAnchor is integrated into Repository Workflow; automatic activation remains unverified.",
             "/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/CATALOG.json"),
            ("YAPLIX", "AI game generation", "Team project for HTML5 game generation, version storage and standalone export.",
             "Ollama Cloud generation and a separate SQLite/HTML check documented. Not all models and devices verified.",
             "/YAPLIX/blob/main/docs/submission-verification.md"),
            ("tinvest-devkit", "Financial API tooling", "Read-only T-Invest API tooling: Decimal, account scope and bounded pagination.",
             "CI for 61ceddf: tests and wheel builds on Windows/Ubuntu; no live brokerage account verification.",
             "/tinvest-devkit/actions/runs/41541475722"),
            ("21%", "Educational platform", "SIGNAL ROOM and MAXIMUS: School 21 finance club portal and cloud-hosted Telegram bot.",
             "Published v0.2.0: feed, Mini App, MATRIX and OASIS; ARENA and ZION are planned.", "/21percent/releases/tag/v0.2.0"))
    }
}


def e(value):
    return html.escape(str(value), quote=True)


def anchor(url, label, cls=""):
    return f'<a href="{e(url)}"' + (f' class="{e(cls)}"' if cls else "") + f'>{e(label)}</a>'


def contact_anchor(lang):
    return (f'<a href="{check_profile.CONTACT_URL}" class="button primary" '
            f'referrerpolicy="no-referrer">{e(check_profile.CONTACT_LABELS[lang])}</a>')


def picture(stem, alt):
    # Explicit theme override is implemented by the local theme script below; default is system preference.
    width, height = IMAGE_SIZES[stem]
    priority = 'loading="eager" fetchpriority="high"' if stem == "talonsqu" else 'loading="lazy" decoding="async"'
    return (f'<picture><source media="(prefers-color-scheme: light)" srcset="assets/{stem}-light.svg">'
            f'<img src="assets/{stem}-dark.svg" alt="{e(alt)}" data-picture="{stem}" '
            f'width="{width}" height="{height}" {priority}></picture>')


def doc_url(name, lang):
    return f"{PROFILE}/blob/main/{name}{'.en' if lang == 'en' else ''}.md"


def profile_schema(lang):
    c = COPY[lang]
    return {
        "@context": "https://schema.org",
        "@type": "ProfilePage",
        "@id": PAGE_URLS[lang] + "#profile",
        "url": PAGE_URLS[lang],
        "name": "TalonSQU — " + c["title"],
        "description": c["lead"],
        "inLanguage": lang,
        "isPartOf": {"@type": "WebSite", "@id": PUBLIC + "#website",
                     "name": "TalonSQU", "url": PUBLIC},
        "mainEntity": {"@type": "Person", "@id": PUBLIC + "#person",
                       "name": "TalonSQU", "url": PUBLIC,
                       "sameAs": [GITHUB]},
    }


def schema_json(lang):
    # HTML is UTF-8. Preserve Unicode while escaping HTML script delimiters.
    return (json.dumps(profile_schema(lang), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))


def render(lang, rows, activity):
    projects.validate_rows(rows)
    releases.validate_rows(activity)
    c = COPY[lang]
    other = "en.html" if lang == "ru" else "index.html"
    other_lang = "en" if lang == "ru" else "ru"
    nav = "".join(anchor("#" + target, label) for target, label in zip(
        ("projects", "library", "activity"), c["nav"]))
    cards = []
    rows_by_project = {row["name"]: row for row in rows}
    copy_by_project = dict(zip(projects.PROJECTS, c["projects"]))
    for i, project in enumerate(DISPLAY_ORDER):
        row = rows_by_project[project]
        name, category, desc, outcome, evidence = copy_by_project[project]
        meta = f"{c['language_label']}: {row['language'] or c['unknown']} · {c['push']}: {row['last_push_utc']}"
        cards.append(
            f'<article class="project{" feature" if i < 3 else ""}">'
            + picture("projects/" + SLUGS[project], name + " — " + category)
            + f'<p class="eyebrow">{e(category)}</p><h3>{anchor(GITHUB + "/" + project, name)}</h3>'
            + f'<p>{e(desc)}</p><p class="outcome">{e(outcome)}</p>'
            + f'<p class="evidence"><a href="{e(GITHUB + evidence)}" aria-label="{e(c["evidence"] + ": " + name)}">{e(c["evidence"])}</a></p>'
            + f'<p class="meta">{e(meta)}</p></article>')
    docs = "".join(f'<a href="{e(doc_url(name, lang))}"><strong>{e(title)}</strong>'
                   f'<span>{e(desc)}</span></a>' for name, title, desc in c["docs"])
    feed = "".join(f'<li><time datetime="{e(row["published_at"])}">{e(row["published_at"][:10])}</time>'
                   f'{anchor(releases.release_url(row["project"], row["tag"]), row["project"] + " " + row["tag"])}'
                   f'<span class="tag">{e(c["pre"] if row["prerelease"] else c["release"])}</span></li>'
                   for row in activity)
    if not feed:
        feed = f'<li>{e(c["empty"])}</li>'
    metrics = "".join(f'<div class="metric"><strong>{value}</strong><span>{e(label)}</span></div>'
                      for value, label in zip((len(rows), len(activity), len(PAGE_URLS)), c["metrics"]))
    system = "".join(f'<div class="system-row"><b>0{i}</b><span>{e(s)}</span></div>'
                     for i, s in enumerate(c["system"], 1))
    principles = "".join(f'<div><h3>{e(t)}</h3><p>{e(d)}</p></div>' for t, d in c["principles"])
    alternates = "\n".join(f'<link rel="alternate" hreflang="{code}" href="{url}">'
                           for code, url in LANGUAGE_URLS.items())
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{e(c["lead"])}">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="google-site-verification" content="{e(GOOGLE_SITE_VERIFICATION)}" />
<meta name="msvalidate.01" content="{e(BING_SITE_VERIFICATION)}" />
<title>TalonSQU — {e(c["title"])}</title>
<link rel="canonical" href="{PAGE_URLS[lang]}">
{alternates}
<meta property="og:type" content="website">
<meta property="og:site_name" content="TalonSQU">
<meta property="og:title" content="TalonSQU — {e(c["title"])}">
<meta property="og:description" content="{e(c["lead"])}">
<meta property="og:url" content="{PAGE_URLS[lang]}">
<meta property="og:image" content="{SOCIAL_URL}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="{SOCIAL_SIZE[0]}">
<meta property="og:image:height" content="{SOCIAL_SIZE[1]}">
<meta property="og:image:alt" content="{e(SOCIAL_ALT[lang])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SOCIAL_URL}">
<meta name="twitter:image:alt" content="{e(SOCIAL_ALT[lang])}">
<script type="application/ld+json">{schema_json(lang)}</script>
<link rel="icon" type="image/svg+xml" href="favicon.svg" sizes="any">
<link rel="stylesheet" href="style.css">
<script src="theme.js" defer></script>
</head>
<body id="top">
<a class="skip" href="#main">{e(c["skip"])}</a>
<header><div class="wrap top">
<a class="brand" href="#top"><span aria-hidden="true">◈</span>TalonSQU</a>
<nav aria-label="{e('Навигация' if lang == 'ru' else 'Navigation')}">{nav}</nav>
<div class="controls"><a href="{other}" hreflang="{other_lang}" lang="{other_lang}">{e(c["language"])}</a>
<button class="theme" type="button" data-theme-toggle data-label-light="{e(c["light"])}" data-label-dark="{e(c["dark"])}" hidden>{e(c["light"])}</button></div>
</div></header>
<main id="main" class="wrap" tabindex="-1">
<section class="hero"><div>
<p class="eyebrow">Software Developer / AI Engineering / Backend / Automation</p>
<h1>{e(c["title"])}</h1><p class="lead">{e(c["lead"])}</p>
<div class="actions">{contact_anchor(lang)}{anchor("#projects", c["primary"], "button")}{anchor(doc_url("CASES", lang), c["secondary"], "button")}</div>
</div><div class="identity">{picture("talonsqu", "TalonSQU — Engineering portfolio")}<div class="system">{system}</div></div></section>
<div class="metrics">{metrics}</div>
<section class="section" id="projects"><p class="eyebrow">01 / Engineering showcase</p><h2>{e(c["featured"])}</h2>
<p class="section-intro">{e(c["projects_intro"])}</p><div class="grid">{"".join(cards[:3])}</div>
<h2 class="subheading">{e(c["others"])}</h2><div class="grid secondary-grid">{"".join(cards[3:])}</div></section>
<section class="section" id="library"><p class="eyebrow">02 / Evidence &amp; knowledge</p><h2>{e(c["docs_title"])}</h2>
<p class="section-intro">{e(c["docs_intro"])}</p><div class="library">{docs}</div>
<div class="credential"><span class="credential-mark" aria-hidden="true">VK</span>
<div><p class="eyebrow">{e(c["credential_title"])}</p><h3>{e(c["credential_course"])}</h3>
<p class="credential-meta">{e(c["credential_meta"])}</p></div>
{anchor(CREDENTIAL_PATH, c["credential_link"], "button")}</div></section>
<section class="section" id="activity"><p class="eyebrow">03 / Engineering activity</p><h2>{e(c["activity"])}</h2>
<p class="section-intro">{e(c["activity_intro"])}</p><ul class="activity">{feed}</ul>
<p>{anchor(doc_url("ACTIVITY", lang), c["activity_link"])}</p><p class="note">{e(c["note"])}</p></section>
<section class="section"><p class="eyebrow">04 / Engineering principles</p><h2>{e(c["principles_title"])}</h2>
<div class="principles">{principles}</div></section>
</main><footer><div class="wrap foot"><span>TalonSQU · AI Engineering / Backend / Automation</span>
<span>{anchor(GITHUB, c["profile_cta"])} · {anchor(PROFILE, c["source"])} · {anchor("#top", c["top"])}</span></div></footer>
</body></html>
"""


class SiteParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.urls = []
        self.lang = None
        self.h1 = 0
        self.in_head = False
        self.csp = []
        self.resource_seen = False
        self.google_verifications = []
        self.bing_verifications = []
        self.canonicals = []
        self.alternates = []
        self.open_graph = []
        self.social_card = []
        self.schema_blocks = []
        self.schema_parts = None
        self.images = {}
        self.icons = []
        self.main_focus = False
        self.evidence_labels = []

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if len(attrs) != len(pairs):
            raise ValueError("duplicate HTML attribute")
        if check_profile.CONTACT_URL in attrs.values():
            if tag != "a" or attrs != {"href": check_profile.CONTACT_URL,
                                        "class": "button primary",
                                        "referrerpolicy": "no-referrer"}:
                raise ValueError("unexpected business contact attributes")
        if any(k.startswith("on") or k == "style" for k in attrs):
            raise ValueError("unexpected inline active content")
        if tag in {"iframe", "object", "embed", "form", "base", "style", "audio", "video", "track"}:
            raise ValueError("unexpected HTML element")
        if tag == "head":
            self.in_head = True
        if tag == "meta" and "http-equiv" in attrs:
            if (not self.in_head or self.resource_seen or
                    attrs != {"http-equiv": "Content-Security-Policy",
                              "content": "default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'"}):
                raise ValueError("unexpected or late HTTP-equivalent metadata")
            self.csp.append(attrs["content"])
        if tag in {"link", "script", "img", "source", "style", "audio", "video", "track"}:
            self.resource_seen = True
        if tag == "link" and attrs.get("rel") == "icon":
            if not self.in_head or attrs != {"rel": "icon", "type": "image/svg+xml",
                                             "href": "favicon.svg", "sizes": "any"}:
                raise ValueError("unexpected favicon")
            self.icons.append(attrs["href"])
        if tag == "link" and attrs.get("rel") in {"canonical", "alternate"}:
            if not self.in_head:
                raise ValueError("SEO link outside head")
            if attrs["rel"] == "canonical":
                self.canonicals.append(attrs.get("href"))
            else:
                self.alternates.append((attrs.get("hreflang"), attrs.get("href")))
            return
        if tag == "meta" and (attrs.get("name") or "").lower() == "google-site-verification":
            if not self.in_head or attrs != {"name": "google-site-verification",
                                             "content": GOOGLE_SITE_VERIFICATION}:
                raise ValueError("unexpected Google site verification metadata")
            self.google_verifications.append(attrs["content"])
        if tag == "meta" and (attrs.get("name") or "").lower() == "msvalidate.01":
            if not self.in_head or attrs != {"name": "msvalidate.01",
                                             "content": BING_SITE_VERIFICATION}:
                raise ValueError("unexpected Bing site verification metadata")
            self.bing_verifications.append(attrs["content"])
        if tag == "meta" and attrs.get("property", "").startswith("og:"):
            if not self.in_head:
                raise ValueError("Open Graph metadata outside head")
            self.open_graph.append((attrs["property"], attrs.get("content")))
        if tag == "meta" and attrs.get("name", "").startswith("twitter:"):
            if not self.in_head:
                raise ValueError("social card metadata outside head")
            self.social_card.append((attrs["name"], attrs.get("content")))
        if tag == "html":
            self.lang = attrs.get("lang")
        if tag == "main" and attrs.get("id") == "main":
            self.main_focus = attrs.get("tabindex") == "-1"
        if tag == "a" and "aria-label" in attrs:
            self.evidence_labels.append(attrs["aria-label"])
        if tag == "h1":
            self.h1 += 1
        if "id" in attrs:
            if attrs["id"] in self.ids:
                raise ValueError("duplicate HTML id")
            self.ids.add(attrs["id"])
        for attr in ("href", "src", "srcset"):
            if attr in attrs:
                self.urls.append(attrs[attr])
        if tag == "img":
            if not attrs.get("alt", "").strip():
                raise ValueError("missing image alt")
            stem = attrs.get("data-picture")
            if stem not in IMAGE_SIZES or stem in self.images:
                raise ValueError("unexpected or duplicate picture")
            width, height = IMAGE_SIZES[stem]
            expected = {"src": f"assets/{stem}-dark.svg", "width": str(width),
                        "height": str(height), "loading": "eager" if stem == "talonsqu" else "lazy"}
            expected.update({"fetchpriority": "high"} if stem == "talonsqu" else {"decoding": "async"})
            if any(attrs.get(key) != value for key, value in expected.items()):
                raise ValueError("incorrect picture loading attributes")
            self.images[stem] = attrs
        if tag == "script":
            if attrs == {"type": "application/ld+json"} and self.in_head:
                if self.schema_parts is not None or self.schema_blocks:
                    raise ValueError("duplicate structured data")
                self.schema_parts = []
            elif attrs != {"src": "theme.js", "defer": None}:
                raise ValueError("unexpected script")


    def handle_data(self, data):
        if self.schema_parts is not None:
            self.schema_parts.append(data)


    def handle_endtag(self, tag):
        if tag == "script" and self.schema_parts is not None:
            self.schema_blocks.append("".join(self.schema_parts))
            self.schema_parts = None
        if tag == "head":
            self.in_head = False


def validate_page(page, lang):
    parser = SiteParser()
    parser.feed(page)
    parser.close()
    if parser.google_verifications != [GOOGLE_SITE_VERIFICATION]:
        raise ValueError("missing or duplicate Google site verification metadata")
    if parser.bing_verifications != [BING_SITE_VERIFICATION]:
        raise ValueError("missing or duplicate Bing site verification metadata")
    if len(parser.csp) != 1:
        raise ValueError("missing or duplicate content security policy")
    if parser.schema_parts is not None or parser.schema_blocks != [schema_json(lang)]:
        raise ValueError("incorrect structured profile data")
    if parser.lang != lang or parser.h1 != 1 or not {"main", "top", "projects", "library", "activity"} <= parser.ids:
        raise ValueError("invalid page structure")
    if (parser.canonicals != [PAGE_URLS[lang]] or len(parser.alternates) != len(LANGUAGE_URLS)
            or dict(parser.alternates) != LANGUAGE_URLS):
        raise ValueError("incorrect canonical or language alternatives")
    expected_og = {"og:type": "website", "og:site_name": "TalonSQU",
                   "og:title": "TalonSQU — " + COPY[lang]["title"],
                   "og:description": COPY[lang]["lead"], "og:url": PAGE_URLS[lang],
                   "og:image": SOCIAL_URL, "og:image:type": "image/png",
                   "og:image:width": str(SOCIAL_SIZE[0]), "og:image:height": str(SOCIAL_SIZE[1]),
                   "og:image:alt": SOCIAL_ALT[lang]}
    if len(parser.open_graph) != len(expected_og) or dict(parser.open_graph) != expected_og:
        raise ValueError("incorrect Open Graph metadata")
    expected_card = {"twitter:card": "summary_large_image", "twitter:image": SOCIAL_URL,
                     "twitter:image:alt": SOCIAL_ALT[lang]}
    if len(parser.social_card) != len(expected_card) or dict(parser.social_card) != expected_card:
        raise ValueError("incorrect social card metadata")
    copy_by_project = dict(zip(projects.PROJECTS, COPY[lang]["projects"]))
    expected_labels = [COPY[lang]["evidence"] + ": " + copy_by_project[name][0]
                       for name in DISPLAY_ORDER]
    if not parser.main_focus or parser.evidence_labels != expected_labels:
        raise ValueError("invalid accessible navigation")
    if parser.icons != ["favicon.svg"]:
        raise ValueError("missing or duplicate favicon")
    if set(parser.images) != set(IMAGE_SIZES):
        raise ValueError("missing website picture")
    if parser.urls.count(check_profile.CONTACT_URL) != 1 or contact_anchor(lang) not in page:
        raise ValueError("missing or duplicate business contact")
    for url in parser.urls:
        if url == check_profile.CONTACT_URL:
            continue
        if url.startswith("#"):
            if url[1:] not in parser.ids:
                raise ValueError("missing page fragment")
        elif url.startswith("https://"):
            if url != GITHUB and not (url.startswith(GITHUB + "/") and check_profile.safe_external(url)):
                raise ValueError("unexpected public URL")
        elif url not in OUTPUTS:
            raise ValueError("missing local website target")
    return parser


def read_source(root, relative):
    path = root / relative
    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root):
        raise ValueError("unsafe website input")
    return path.read_bytes()


def validate_social_image(data):
    if (len(data) > 32_000 or data[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
            or (int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")) != SOCIAL_SIZE
            or hashlib.sha256(data).hexdigest() != SOCIAL_SHA256):
        raise ValueError("invalid social preview image")
    return data


def validate_credential(data):
    if (len(data) != CREDENTIAL_SIZE or not data.startswith(b"%PDF-")
            or hashlib.sha256(data).hexdigest() != CREDENTIAL_SHA256):
        raise ValueError("invalid credential PDF")
    return data


def sitemap():
    entries = "".join(f"  <url><loc>{url}</loc></url>\n" for url in PAGE_URLS.values())
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + entries + "</urlset>\n").encode("utf-8")


def page_budget(outputs):
    # Raw bytes, one language and one theme; excludes social preview, sitemap and manifest.
    rows = []
    for page in ("index.html", "en.html"):
        for theme in ("dark", "light"):
            core = (page, "style.css", "theme.js", "favicon.svg", f"assets/talonsqu-{theme}.svg")
            deferred = tuple(f"assets/{stem}-{theme}.svg" for stem in IMAGE_SIZES if stem != "talonsqu")
            critical = sum(len(outputs[name]) for name in core)
            full = critical + sum(len(outputs[name]) for name in deferred)
            if critical > MAX_CRITICAL_BYTES or full > MAX_PAGE_BYTES:
                raise ValueError("page payload budget exceeded")
            rows.append({"page": page, "theme": theme, "critical_bytes": critical,
                         "full_bytes": full, "critical_resources": len(core),
                         "full_resources": len(core + deferred)})
    return rows


def assemble(root, source):
    root = root.resolve()
    if not re.fullmatch(r"[a-f0-9]{40}", source):
        raise ValueError("invalid source SHA")
    rows = projects.validate_rows(json.loads(read_source(root, projects.SNAPSHOT)))
    activity = releases.validate_rows(json.loads(read_source(root, releases.SNAPSHOT)))
    if projects.check(root) != len(rows) or releases.check(root) != len(activity):
        raise ValueError("snapshot mismatch")
    outputs = {}
    for lang, name in (("ru", "index.html"), ("en", "en.html")):
        page = render(lang, rows, activity)
        validate_page(page, lang)
        outputs[name] = page.encode("utf-8")
    outputs["style.css"] = read_source(root, "site/style.css")
    outputs["theme.js"] = read_source(root, "site/theme.js")
    outputs["favicon.svg"] = read_source(root, "site/favicon.svg")
    check_profile.svg_check(root / "site/favicon.svg")
    outputs["sitemap.xml"] = sitemap()
    outputs[SOCIAL_PATH] = validate_social_image(read_source(root, "site/social.png"))
    outputs[CREDENTIAL_PATH] = validate_credential(read_source(root, CREDENTIAL_PATH))
    for name in ASSETS:
        relative = "assets/" + name
        content = read_source(root, relative)
        check_profile.svg_check(root / relative)
        stem = name.rsplit("-", 1)[0]
        svg = ET.fromstring(content)
        if (svg.get("width"), svg.get("height")) != tuple(map(str, IMAGE_SIZES[stem])):
            raise ValueError("SVG dimensions do not match HTML")
        outputs[relative] = content
    manifest = {"source": source, "files": {name: hashlib.sha256(data).hexdigest()
                                           for name, data in sorted(outputs.items())}}
    outputs["build.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    if set(outputs) != OUTPUTS or sum(map(len, outputs.values())) > MAX_BYTES:
        raise ValueError("website output scope or size exceeded")
    page_budget(outputs)
    return outputs


def build(root, output, source):
    root, output = root.resolve(), output.resolve()
    if output.exists() or output.is_relative_to(root):
        raise ValueError("output must be a new directory outside the repository")
    outputs = assemble(root, source)
    output.mkdir(parents=True)
    for name, data in sorted(outputs.items()):
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(f"Website: {len(outputs)} files, {sum(map(len, outputs.values()))} bytes; PASS")
    for row in page_budget(outputs):
        print("Page budget: " + json.dumps(row, sort_keys=True))
    return outputs


def verify_retired(opener):
    for path in RETIRED_PATHS:
        url = PUBLIC + path
        req = Request(url, headers={"User-Agent": "TalonSQU-portfolio-verifier",
                                    "Cache-Control": "no-cache"})
        try:
            with opener.open(req, timeout=10) as response:
                status = response.status
        except HTTPError as exc:
            with exc:
                status = exc.code
        if status not in (404, 410):
            raise ValueError(f"{url}: expected retired HTTP 404/410, got {status}")
        print(f"Retired asset: {path} HTTP {status}; PASS")


def sitemap_mime_category(headers):
    if headers.get("Content-Type") is None:
        return "MISSING"
    mime = headers.get_content_type()
    return mime if mime in ("application/xml", "text/xml", "text/plain",
                            "application/octet-stream", "text/html") else "OTHER"


def verify_public(root, source):
    outputs = assemble(root, source)
    if set(RETIRED_PATHS) & outputs.keys():
        raise ValueError("retired asset present in current build")
    opener = build_opener(ProxyHandler({}), projects.NoRedirect())
    targets = [(PUBLIC + name, name, data) for name, data in sorted(outputs.items())]
    # The canonical landing URL is not the literal index.html artifact URL.
    targets.append((PUBLIC, "index.html", outputs["index.html"]))
    # Pages propagation may lag the deployment job; bounded retries, no token or redirects.
    for attempt in range(6):
        try:
            sitemap_mime = None
            for url, name, data in targets:
                req = Request(url, headers={"User-Agent": "TalonSQU-portfolio-verifier",
                                                       "Cache-Control": "no-cache"})
                with opener.open(req, timeout=10) as response:
                    if name in ("index.html", "en.html") and response.headers.get_content_type() != "text/html":
                        raise ValueError(f"{url}: unexpected published HTML MIME type")
                    if name == "favicon.svg" and response.headers.get_content_type() != "image/svg+xml":
                        raise ValueError("unexpected published favicon MIME type")
                    if name == CREDENTIAL_PATH and response.headers.get_content_type() != "application/pdf":
                        raise ValueError("unexpected published credential MIME type")
                    if name == SOCIAL_PATH and response.headers.get_content_type() != "image/png":
                        raise ValueError("unexpected published social image MIME type")
                    if response.status != 200 or response.read(len(data) + 1) != data:
                        raise ValueError(f"{url}: published bytes differ")
                    if name == "sitemap.xml":
                        sitemap_mime = sitemap_mime_category(response.headers)
            verify_retired(opener)
            print(f"Public sitemap: HTTP 200; exact bytes; MIME={sitemap_mime}; observation only")
            print(f"Public website: {len(outputs)} exact files; PASS")
            print("Canonical homepage: exact HTML bytes and MIME; PASS")
            return
        except (OSError, ValueError):
            if attempt == 5:
                raise
            time.sleep(5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--source", required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--verify-public", action="store_true")
    args = parser.parse_args()
    try:
        if args.verify_public:
            verify_public(args.root, args.source)
        else:
            build(args.root, args.output, args.source)
    except (OSError, ValueError, TypeError) as exc:
        print(f"Website: FAIL ({type(exc).__name__}: {exc})")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
