"""Measure real Chrome navigation of a local build or the fixed public portfolio.

Uses only the Python standard library and the preinstalled Chrome/ChromeDriver.
Timings are diagnostic, not field Core Web Vitals or deterministic thresholds.
"""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import shutil
import socket
from statistics import median
import subprocess
import sys
import threading
import time
from urllib.request import ProxyHandler, Request, build_opener

from build_website import OUTPUTS, PUBLIC
from check_profile import CONTACT_URL, CONTACT_LABELS

OPENER = build_opener(ProxyHandler({}))

LAB_NETWORK = {"urlPattern": "", "latency": 150,
               "downloadThroughput": 200_000, "uploadThroughput": 93_750}
LAB_REPEATS = 3
LAB_METRICS = ("fcp_ms", "lcp_ms", "cls", "response_start_ms", "load_ms")

OBSERVE = """
window.__portfolioPerf = {lcp: null, cls: null};
if (PerformanceObserver.supportedEntryTypes.includes('largest-contentful-paint')) {
  new PerformanceObserver(list => {
    for (const entry of list.getEntries()) window.__portfolioPerf.lcp = entry.startTime;
  }).observe({type: 'largest-contentful-paint', buffered: true});
}
if (PerformanceObserver.supportedEntryTypes.includes('layout-shift')) {
  let first = 0, last = 0, score = 0;
  new PerformanceObserver(list => {
    for (const entry of list.getEntries()) {
      if (entry.hadRecentInput) continue;
      if (!score || entry.startTime - last > 1000 || entry.startTime - first > 5000) {
        first = entry.startTime;
        score = 0;
      }
      score += entry.value;
      last = entry.startTime;
      window.__portfolioPerf.cls = Math.max(window.__portfolioPerf.cls, score);
    }
  }).observe({type: 'layout-shift', buffered: true});
  window.__portfolioPerf.cls = 0;
}
"""

MEASURE = """
const n = performance.getEntriesByType('navigation')[0];
const entries = performance.getEntriesByType('resource');
const fcp = performance.getEntriesByName('first-contentful-paint')[0];
const hero = document.querySelector('img[data-picture="talonsqu"]');
const root = document.documentElement;
return {
  url: location.href, viewport_width: window.innerWidth,
  client_width: root.clientWidth, scroll_width: root.scrollWidth,
  complete: document.readyState === 'complete', hero_loaded: !!hero?.naturalWidth,
  fcp_ms: fcp ? Math.round(fcp.startTime) : null,
  lcp_ms: window.__portfolioPerf.lcp === null ? null : Math.round(window.__portfolioPerf.lcp),
  cls: window.__portfolioPerf.cls === null ? null : Math.round(window.__portfolioPerf.cls * 10000) / 10000,
  load_ms: Math.round(n.loadEventEnd),
  response_start_ms: Math.round(n.responseStart),
  resources: 1 + entries.length,
  decoded_bytes: n.decodedBodySize + entries.reduce((sum, e) => sum + e.decodedBodySize, 0),
  transfer_bytes: n.transferSize + entries.reduce((sum, e) => sum + e.transferSize, 0),
  unexpected_resources: entries.map(e => e.name).filter(url => !url.startsWith(arguments[0]))
};
"""

LOAD_IMAGES = """
const done = arguments[arguments.length - 1];
(async () => {
  const result = [];
  for (const img of document.querySelectorAll('img[data-picture]')) {
    img.scrollIntoView({block: 'center', behavior: 'instant'});
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    await img.decode();
    result.push({stem: img.dataset.picture, url: img.currentSrc, width: img.naturalWidth});
  }
  return result;
})().then(done, error => done({error: String(error)}));
"""


ACCESSIBILITY = """
const root = document.documentElement;
const css = getComputedStyle(root);
const value = key => css.getPropertyValue('--' + key).trim();
const lum = hex => {
  const full = hex.length === 4 ? '#' + [...hex.slice(1)].map(c => c+c).join('') : hex;
  return [1,3,5].map(i => parseInt(full.slice(i,i+2),16)/255)
    .map(x => x <= .04045 ? x/12.92 : ((x+.055)/1.055)**2.4)
    .reduce((a,x,i) => a+x*[.2126,.7152,.0722][i],0);
};
const contrast = (a,b) => {
  const x = lum(value(a)), y = lum(value(b));
  return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);
};
const backgrounds = ['bg','panel','panel2'];
const textMin = Math.min(...['text','muted','accent','violet'].flatMap(a => backgrounds.map(b => contrast(a,b))));
const controlMin = Math.min(...backgrounds.map(b => contrast('control-line',b)));
const buttonMin = Math.min(contrast('button','accent'),contrast('button','violet'));
const targets = [...document.querySelectorAll('.brand, nav a, .controls a, .theme, .button')];
return {text_min: textMin, control_min: controlMin, button_min: buttonMin,
  focus_min: Math.min(...backgrounds.map(b => contrast('accent',b))),
  target_min_height: Math.min(...targets.map(a => a.getBoundingClientRect().height)),
  target_min_width: Math.min(...targets.map(a => a.getBoundingClientRect().width)),
  scroll_width: root.scrollWidth, client_width: root.clientWidth,
  main_count: document.querySelectorAll('main').length,
  lang: root.lang, motion: css.scrollBehavior};
"""


def validate_theme_journey(state, expected_url, lang, scheme, explicit):
    """Check observable state rather than just the requested preference."""
    expected_theme = scheme if explicit else None
    if (state["url"] != expected_url or state["lang"] != lang
            or state["scheme"] != scheme or state["theme"] != expected_theme
            or state["hidden"] != (not explicit)
            or state["display"] == "none" and explicit
            or state["display"] != "none" and not explicit
            or state["projects"] != 5 or not state["main_visible"]
            or state["scroll"] > state["client"] + 1):
        raise ValueError(f"theme/navigation journey failed: {state}")


def check_theme_journey(call, cdp, lang, theme, origin, page):
    """Exercise native navigation, persistent override and missing theme script."""
    opposite = "light" if theme == "dark" else "dark"
    other_page = "en.html" if lang == "ru" else "index.html"
    other_lang = "en" if lang == "ru" else "ru"
    def execute(script):
        return call("/execute/sync", {"script": script, "args": []})

    def click(selector):
        element = call("/element", {"using": "css selector", "value": selector})
        call("/element/" + element["element-6066-11e4-a52e-4f735466cecf"] + "/click", {})

    def verify(expected_url, expected_lang, scheme, explicit):
        state = execute("""const r=document.documentElement, b=document.querySelector('[data-theme-toggle]');
          return {url:location.href,lang:r.lang,theme:r.dataset.theme||null,
            scheme:getComputedStyle(r).colorScheme,hidden:b.hidden,
            display:getComputedStyle(b).display,projects:document.querySelectorAll('.project').length,
            main_visible:document.querySelector('main').getBoundingClientRect().height>0,
            scroll:r.scrollWidth,client:r.clientWidth};""")
        validate_theme_journey(state, expected_url, expected_lang, scheme, explicit)
        images = call("/execute/async", {"script": LOAD_IMAGES, "args": []})
        if (not isinstance(images, list) or len(images) != 6
                or any(not item["width"] or item["url"] != origin + "assets/"
                       + item["stem"] + "-" + scheme + ".svg" for item in images)):
            raise ValueError(f"theme journey images failed: {images}")
        execute("window.scrollTo(0,0)")

    # The preceding native keyboard test stored the original theme. Change the
    # simulated system preference so a missing persistence mechanism cannot pass.
    cdp("Emulation.setEmulatedMedia", {"features": [
        {"name": "prefers-color-scheme", "value": opposite},
        {"name": "prefers-reduced-motion", "value": "reduce"}]})
    call("/url", {"url": origin + page + "?journey=persist"})
    verify(origin + page + "?journey=persist", lang, theme, True)
    click(".controls a[hreflang]")
    verify(origin + other_page, other_lang, theme, True)
    if execute("return localStorage.getItem('talonsqu-theme')") != theme:
        raise ValueError("theme preference was not persisted")

    # Block only the application's sole executable script; WebDriver remains
    # available for inspecting the real fallback DOM. Keep the saved override
    # as a negative control: the site must now follow the system preference.
    cdp("Network.setBlockedURLs", {"urls": [origin + "theme.js"]})
    try:
        call("/url", {"url": origin + other_page + "?journey=fallback"})
        verify(origin + other_page + "?journey=fallback", other_lang, opposite, False)
        click("nav a[href='#projects']")
        if execute("return location.hash") != "#projects":
            raise ValueError("fragment navigation failed without theme script")
        click(".controls a[hreflang]")
        verify(origin + page, lang, opposite, False)
    finally:
        cdp("Network.setBlockedURLs", {"urls": []})
    print("Theme journey: " + json.dumps({
        "lang": lang, "system_theme": opposite, "stored_theme": theme,
        "reload": "PASS", "language_navigation": "PASS",
        "script_unavailable": "PASS", "fallback_language_navigation": "PASS",
        "fallback_fragment_navigation": "PASS", "images": "PASS",
        "scope": "public" if origin == PUBLIC else "loopback"}, sort_keys=True), flush=True)


def check_accessibility(call, cdp, lang, theme, origin, page):
    def execute(script, args=None):
        return call("/execute/sync", {"script": script, "args": args or []})

    def key(name):
        # W3C WebDriver keyboard actions synthesize the native activation sequence,
        # including the character event that raw CDP keyDown can omit.
        value = {"Tab": "\ue004", "Enter": "\ue007", "Space": " "}[name]
        call("/actions", {"actions": [{"type": "key", "id": "portfolio-keyboard",
             "actions": [{"type": "keyDown", "value": value},
                         {"type": "keyUp", "value": value}]}]})

    def focus():
        return execute("""const a=document.activeElement, s=getComputedStyle(a);
          return {id:a.id, href:a.getAttribute('href'), theme:a.hasAttribute('data-theme-toggle'),
                  label:a.getAttribute('aria-label'), text:a.textContent.trim(), visible:a.matches(':focus-visible'),
                  outline:parseFloat(s.outlineWidth), clip:s.clipPath};""")

    cdp("Emulation.setEmulatedMedia", {"features": [
        {"name": "prefers-color-scheme", "value": theme},
        {"name": "prefers-reduced-motion", "value": "reduce"}]})
    execute("window.scrollTo(0,0)")
    palette = execute(ACCESSIBILITY)
    if (any(palette[key] is None for key in ("text_min", "button_min", "control_min", "focus_min"))
            or min(palette["text_min"], palette["button_min"]) < 4.5
            or min(palette["control_min"], palette["focus_min"]) < 3
            or palette["target_min_height"] < 44 or palette["target_min_width"] < 24
            or palette["main_count"] != 1 or palette["lang"] != lang
            or palette["motion"] != "auto"):
        raise ValueError(f"accessibility palette or semantics failed: {palette}")
    key("Tab")
    active = focus()
    if active["href"] != "#main" or not active["visible"] or active["outline"] < 3 or active["clip"] != "none":
        raise ValueError(f"skip link is not visibly focused: {active}")
    key("Enter")
    if focus()["id"] != "main":
        raise ValueError("skip link did not focus main")
    # Fresh navigation resets browser focus; verify native Tab order.
    call("/url", {"url": origin + page + "?a11y=keyboard"})
    expected = ["#main", "#top", "#projects", "#library", "#activity",
                "en.html" if lang == "ru" else "index.html"]
    for href in expected:
        key("Tab")
        active = focus()
        if active["href"] != href or not active["visible"] or active["outline"] < 3:
            raise ValueError(f"keyboard order expected {href}: {active}")
    key("Tab")
    active = focus()
    if not active["theme"] or not active["label"] or not active["visible"] or active["outline"] < 3:
        raise ValueError(f"theme button cannot be reached: {active}")
    opposite = "light" if theme == "dark" else "dark"
    execute("""
      window.__themeKeys = [];
      const button = document.querySelector('[data-theme-toggle]');
      for (const type of ['keydown', 'keypress', 'keyup', 'click']) {
        button.addEventListener(type, event => {
          window.__themeKeys.push({type, key:event.key || '', trusted:event.isTrusted});
        });
      }
    """)
    def theme_state():
        return execute("""
          return {theme:document.documentElement.dataset.theme || null,
                  label:document.querySelector('[data-theme-toggle]').getAttribute('aria-label'),
                  events:window.__themeKeys};
        """)
    for press, expected_theme in (("Enter", opposite), ("Space", theme)):
        before = theme_state()
        key(press)
        after = theme_state()
        new_events = after["events"][len(before["events"]):]
        if (after["theme"] != expected_theme or after["label"] == before["label"]
                or not focus()["theme"]
                or sum(event["type"] == "click" and event["trusted"] for event in new_events) != 1):
            raise ValueError(f"keyboard theme toggle {press} failed: {after}")
        if press == "Enter":
            other_palette = execute(ACCESSIBILITY)
    if (any(other_palette[key] is None for key in ("text_min", "button_min", "control_min", "focus_min"))
            or min(other_palette["text_min"], other_palette["button_min"]) < 4.5
            or min(other_palette["control_min"], other_palette["focus_min"]) < 3):
        raise ValueError(f"alternate theme contrast failed: {other_palette}")
    key("Tab")
    active = focus()
    if (active["href"] != CONTACT_URL or active["text"] != CONTACT_LABELS[lang]
            or not active["visible"] or active["outline"] < 3):
        raise ValueError(f"business contact keyboard focus failed: {active}")
    # Do not activate the link: external messaging is owner-attested, not a browser CI action.
    cdp("Emulation.setDeviceMetricsOverride",
        {"width": 320, "height": 720, "deviceScaleFactor": 1, "mobile": True})
    for scale in ("100%", "200%"):
        # Simulate root text enlargement and WCAG text-spacing overrides separately
        # from browser zoom; inject only in the disposable test browser.
        resized = execute("""
          document.documentElement.style.fontSize=arguments[0];
          const root=document.documentElement;
          return {client:root.clientWidth, scroll:root.scrollWidth,
                  size:parseFloat(getComputedStyle(document.body).fontSize)};
        """, [scale])
        if resized["client"] != 320 or resized["scroll"] > 321 or resized["size"] < (32 if scale == "200%" else 16):
            raise ValueError(f"320px reflow/text enlargement failed: {resized}")
    execute("document.documentElement.style.fontSize='100%'")
    spaced = execute("""
      for (const e of document.querySelectorAll('body *')) {
        e.style.lineHeight='1.5'; e.style.letterSpacing='.12em'; e.style.wordSpacing='.16em';
        if (e.tagName === 'P') e.style.marginBottom='2em';
      }
      return {client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth};
    """)
    if spaced["client"] != 320 or spaced["scroll"] > 321:
        raise ValueError(f"text spacing reflow failed: {spaced}")
    check_theme_journey(call, cdp, lang, theme, origin, page)
    print("Accessibility: " + json.dumps({"lang": lang, "theme": theme,
          "palette": palette, "alternate_theme": other_palette,
          "keyboard": "PASS", "contact_focus": "PASS", "theme_enter_space": "PASS", "skip_link": "PASS", "reflow_320": "PASS",
          "text_resize_200": "PASS", "text_spacing": "PASS",
          "scope": "public" if origin == PUBLIC else "loopback"}, sort_keys=True), flush=True)


def driver_request(base, path, payload=None, method=None):
    data = None if payload is None else json.dumps(payload).encode()
    request = Request(base + path, data=data, method=method,
                      headers={"Content-Type": "application/json"})
    with OPENER.open(request, timeout=40) as response:
        return json.load(response)["value"]


class LoopbackHandler(SimpleHTTPRequestHandler):
    """Serve the disposable local build and retain context for response aborts."""

    def log_message(self, *_):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def copyfile(self, source, outputfile):
        try:
            return super().copyfile(source, outputfile)
        except BrokenPipeError:
            # Only known artifact paths are logged; no query, headers or body.
            path = self.path.partition("?")[0]
            if path != "/" and path not in {"/" + name for name in OUTPUTS}:
                path = "UNEXPECTED_PATH"
            print("Loopback response aborted: " + json.dumps(
                {"path": path, "error": "BrokenPipeError"}, sort_keys=True),
                file=sys.stderr, flush=True)
            raise


@contextmanager
def local_site(directory):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(LoopbackHandler, directory=directory)) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join(timeout=5)


@contextmanager
def chrome_driver():
    driver = shutil.which("chromedriver")
    if not driver and os.environ.get("CHROMEWEBDRIVER"):
        driver = str(Path(os.environ["CHROMEWEBDRIVER"]) / "chromedriver")
    if not driver:
        raise RuntimeError("ChromeDriver is required; use the documented CI runner")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    with subprocess.Popen([driver, f"--port={port}", "--allowed-ips=127.0.0.1"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as process:
        try:
            for _ in range(50):
                if process.poll() is not None:
                    raise RuntimeError("ChromeDriver exited")
                try:
                    if driver_request(base, "/status").get("ready"):
                        break
                except OSError:
                    pass
                time.sleep(0.2)
            else:
                raise RuntimeError("ChromeDriver did not become ready")
            yield base
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def paint_coverage(stats):
    """Distinguish unavailable observations from real zero; never gate on speed."""
    coverage = {}
    for key in ("fcp_ms", "lcp_ms", "cls"):
        value = stats[key]
        if value is None:
            coverage[key] = "NOT_MEASURED"
        elif type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f"invalid browser metric {key}: {value!r}")
        else:
            coverage[key] = "MEASURED"
    return coverage


def rule_observed(entries, target, rule_id):
    """Match the main-document request to its extra info regardless of event order."""
    document_ids, throttled_ids = set(), set()
    for entry in entries:
        event = json.loads(entry["message"])["message"]
        params = event.get("params", {})
        if (event["method"] == "Network.requestWillBeSent"
                and params.get("type") == "Document"
                and params.get("request", {}).get("url") == target):
            document_ids.add(params["requestId"])
        elif (event["method"] == "Network.requestWillBeSentExtraInfo"
              and params.get("appliedNetworkConditionsId") == rule_id):
            throttled_ids.add(params["requestId"])
    return len(document_ids) == 1 and document_ids <= throttled_ids


def summarize_lab(samples):
    if len(samples) != LAB_REPEATS:
        raise ValueError("unexpected mobile lab sample count")
    result = {}
    for key in LAB_METRICS:
        values = [sample[key] for sample in samples if sample[key] is not None]
        if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0
               for value in values):
            raise ValueError(f"invalid mobile lab metric: {key}")
        result[key] = {"measured": len(values), "samples": len(samples),
                       "min": min(values) if values else None,
                       "median": median(values) if values else None,
                       "max": max(values) if values else None}
    return result


CSP_PROBE = """
const done = arguments[arguments.length - 1], target = arguments[0];
const events = [], root = document.documentElement;
const listener = e => events.push({directive:e.effectiveDirective, blocked:e.blockedURI,
                                    disposition:e.disposition, trusted:e.isTrusted});
document.addEventListener('securitypolicyviolation', listener);
const script = document.createElement('script'), style = document.createElement('style');
window.__cspProbeExecuted = false;
script.textContent = 'window.__cspProbeExecuted = true';
style.textContent = ':root { --csp-probe-marker: executed; }';
(async () => {
    document.head.append(script, style);
    const img = new Image();
    const imageLoaded = new Promise(resolve => {
        img.onload = () => resolve(true);
        img.onerror = () => resolve(false);
        img.src = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
    });
    const fetched = fetch(target).then(() => true, () => false);
    const timeout = new Promise(resolve => setTimeout(() => resolve(null), 3000));
    const [image, connect] = await Promise.race([
        Promise.all([imageLoaded, fetched]), timeout
    ]) || [null, null];
    const expected = new Set(['script-src-elem','style-src-elem','img-src','connect-src']);
    for (let n = 0; n < 20 && ![...expected].every(d => events.some(e => e.directive === d)); n++) {
        await new Promise(resolve => setTimeout(resolve, 50));
    }
    return {script_executed:window.__cspProbeExecuted,
            style_applied:getComputedStyle(root).getPropertyValue('--csp-probe-marker').trim() !== '',
            image_loaded:image, fetch_resolved:connect, events};
})().then(result => done(result), error => done({error:String(error)})).finally(() => {
    document.removeEventListener('securitypolicyviolation', listener);
    script.remove(); style.remove(); delete window.__cspProbeExecuted;
});
"""


def validate_csp_probe(result, target):
    """Require the blocked effect AND browser-originated enforcing evidence."""
    outcomes = ("script_executed", "style_applied", "image_loaded", "fetch_resolved")
    if not isinstance(result, dict) or any(result.get(key) is not False for key in outcomes):
        raise ValueError(f"CSP operation not demonstrably blocked: {result}")
    events = result.get("events", [])
    expected = {"script-src-elem": "inline", "style-src-elem": "inline",
                "img-src": "data", "connect-src": target}
    for directive, blocked in expected.items():
        if not any(event.get("directive") == directive and event.get("blocked") == blocked
                   and event.get("disposition") == "enforce" and event.get("trusted") is True
                   for event in events):
            raise ValueError(f"missing enforced CSP evidence for {directive}: {events}")


def check_csp(call, origin, page):
    # All active probes are restricted to our disposable loopback browser.
    if not origin.startswith("http://127.0.0.1:"):
        raise ValueError("CSP probes require loopback")
    call("/url", {"url": origin + page + "?csp=probe"})
    target = origin + "theme.js?csp_probe=1"
    result = call("/execute/async", {"script": CSP_PROBE, "args": [target]})
    validate_csp_probe(result, target)
    print("CSP enforcement: " + json.dumps({
        "page": page, "scope": "loopback", "inline_script": "PASS",
        "inline_style": "PASS", "data_image": "PASS", "connect": "PASS"
    }, sort_keys=True), flush=True)


def measure(base, origin, page, viewport, theme, *, lab=False, throttled=False):
    width, height, mobile = viewport
    args = ["--headless", "--disable-dev-shm-usage", "--disable-background-networking",
            "--no-first-run", "--no-default-browser-check", "--no-proxy-server"]
    if getattr(os, "geteuid", lambda: 1)() == 0:
        raise RuntimeError("Run browser measurements as a non-root user")
    if throttled and not lab:
        raise ValueError("network throttling is restricted to the mobile lab")
    capabilities = {"browserName": "chrome", "goog:chromeOptions": {"args": args},
                    "timeouts": {"pageLoad": 30000, "script": 30000, "implicit": 0}}
    if lab:
        capabilities["goog:loggingPrefs"] = {"performance": "ALL"}
    session = driver_request(base, "/session", {"capabilities": {"alwaysMatch": capabilities}})
    prefix = "/session/" + session["sessionId"]

    def call(path, payload=None):
        return driver_request(base, prefix + path, payload)

    def cdp(command, params):
        return call("/goog/cdp/execute", {"cmd": command, "params": params})

    try:
        cdp("Emulation.setDeviceMetricsOverride",
            {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": mobile})
        cdp("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-color-scheme", "value": theme}]})
        cdp("Network.enable", {})
        cdp("Network.setCacheDisabled", {"cacheDisabled": True})
        rule_id = None
        if throttled:
            rules = cdp("Network.emulateNetworkConditionsByRule", {
                "offline": False, "matchedNetworkConditions": [LAB_NETWORK]})["ruleIds"]
            if len(rules) != 1 or not rules[0]:
                raise ValueError("mobile lab network rule not registered")
            rule_id = rules[0]
        cdp("Page.addScriptToEvaluateOnNewDocument", {"source": OBSERVE})
        target = origin + page
        call("/url", {"url": target})
        # Allow buffered paint observers to deliver; timings remain diagnostic.
        for _ in range(6):
            time.sleep(0.5)
            stats = call("/execute/sync", {"script": MEASURE, "args": [origin]})
            if stats["fcp_ms"] is not None and stats["lcp_ms"] is not None:
                break
        if (stats["url"] != target or not stats["complete"] or not stats["hero_loaded"]
                or stats["viewport_width"] != width or stats["scroll_width"] > stats["client_width"] + 1
                or stats["unexpected_resources"] or stats["fcp_ms"] is None
                or stats["load_ms"] <= 0):
            raise ValueError(f"browser page check failed: {stats}")
        if not lab:
            images = call("/execute/async", {"script": LOAD_IMAGES, "args": []})
            if (not isinstance(images, list) or len(images) != 6
                    or any(not item["width"] or item["url"] != origin + "assets/"
                           + item["stem"] + "-" + theme + ".svg" for item in images)):
                raise ValueError(f"browser image check failed: {images}")
        if throttled and not rule_observed(call("/se/log", {"type": "performance"}), target, rule_id):
            raise ValueError("mobile lab network rule not observed on document request")
        coverage = paint_coverage(stats)
        stats.update({"paint_coverage": coverage, "browser_cache_disabled": True,
                      "network_throttled": throttled,
                      "page": page, "theme": theme, "viewport": [width, height],
                      "mobile_viewport": mobile, "browser": session["capabilities"]["browserVersion"],
                      "scope": "public" if origin == PUBLIC else "loopback"})
        if lab:
            stats["network_rule_verified"] = throttled
            print("Mobile lab sample: " + json.dumps(stats, sort_keys=True), flush=True)
            return stats
        print("Browser performance: " + json.dumps(stats, sort_keys=True), flush=True)
        call("/url", {"url": target + "?a11y=skip"})
        check_accessibility(call, cdp, "ru" if page == "index.html" else "en", theme, origin, page)
        if origin != PUBLIC:
            check_csp(call, origin, page)
        return coverage
    finally:
        driver_request(base, prefix, method="DELETE")


def run(origin):
    coverage = []
    with chrome_driver() as base:
        for page in ("index.html", "en.html"):
            for viewport, theme in (((1440, 900, False), "dark"), ((390, 844, True), "light")):
                coverage.append(measure(base, origin, page, viewport, theme))
    measured = {key: sum(item[key] == "MEASURED" for item in coverage)
                for key in ("fcp_ms", "lcp_ms", "cls")}
    print("Paint metric coverage: " + json.dumps(
        {"scenarios": len(coverage), "measured": measured}, sort_keys=True))
    print("Browser performance: 4/4 navigation and image checks; PASS")
    print("Accessibility: 4/4 targeted browser checks; PASS")
    print("Theme journey: 4/4 persistence and script fallback checks; PASS")
    if origin != PUBLIC:
        print("CSP enforcement: 16/16 blocked operations with trusted events; PASS")


def run_mobile_lab(origin):
    """Separate navigation-only loopback experiment; no timing acceptance thresholds."""
    print("Mobile lab configuration: " + json.dumps({
        "repeats_per_page_and_condition": LAB_REPEATS, "network": LAB_NETWORK,
        "cpu_throttled": False, "viewport": [390, 844], "theme": "light",
        "scope": "loopback", "browser_cache_disabled": True}, sort_keys=True), flush=True)
    with chrome_driver() as base:
        for page in ("index.html", "en.html"):
            samples = {False: [], True: []}
            for repeat in range(LAB_REPEATS):
                for throttled in ((False, True) if repeat % 2 == 0 else (True, False)):
                    samples[throttled].append(measure(base, origin, page, (390, 844, True),
                                                       "light", lab=True, throttled=throttled))
            for throttled, values in samples.items():
                print("Mobile lab summary: " + json.dumps({
                    "page": page, "network_throttled": throttled,
                    "metrics": summarize_lab(values)}, sort_keys=True), flush=True)
    print("Mobile lab: 12/12 navigation samples; PASS (diagnostic, not field CWV)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--directory", type=Path)
    mode.add_argument("--public", action="store_true")
    parser.add_argument("--mobile-lab", action="store_true",
                        help="run a separate repeated network lab on a local build")
    args = parser.parse_args()
    if args.mobile_lab and args.public:
        parser.error("--mobile-lab requires --directory")
    if args.public:
        run(PUBLIC)
    else:
        directory = args.directory.resolve()
        if not (directory / "build.json").is_file():
            raise ValueError("expected a built portfolio directory")
        with local_site(str(directory)) as origin:
            if args.mobile_lab:
                run_mobile_lab(origin)
            else:
                run(origin)


if __name__ == "__main__":
    main()
