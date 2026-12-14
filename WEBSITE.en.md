# Developer website

[Русский](WEBSITE.md) · **English**

[Full portfolio](PORTFOLIO.en.md)

## Architecture

Static bilingual showcase without an application server, external fonts, analytics, JavaScript libraries or new runtime dependencies. It uses existing SVGs, system fonts, responsive CSS and a small local theme switch. Without JavaScript, both language pages, system theme and all resources remain available. Projects, releases and dates come from two validated public snapshots; textual outcomes are based on the portfolio. Display order is independent of snapshot order: TESSERA, 21%, YAPLIX are featured; tinvest-devkit, ScopeAnchor and FlowParity follow.

`scripts/build_website.py` creates only two HTML pages, CSS, JS, 14 SVG banners, a separate SVG favicon, one PNG social preview, a sitemap.xml and a hash manifest in a new directory outside the repository. The build checks snapshot consistency, HTML links, structure, SVGs and a 160,000-byte budget. Generated files are not committed.

## Search discoverability

Both language pages contain self-referential absolute canonical URLs, reciprocal absolute hreflang links for ru and en, and x-default pointing to the Russian landing page. sitemap.xml lists the two canonical URLs. Open Graph and X card metadata reference a shared 1200×630 branded PNG (6,610 bytes), localized alternative text and page metadata. The preview uses the accepted dark palette and TalonSQU emblem. The build verifies dimensions, PNG header and exact SHA-256; public verification also checks MIME type and bytes. Actual preview rendering depends on the platform and its cache. The generator and tests validate metadata, and the public check verifies exact sitemap bytes. This establishes technical readiness for indexing, not a guarantee of inclusion or ranking. The shared host's root robots.txt is outside this repository's control.

## Structured data

Each HTML page contains one inert Schema.org JSON-LD block of type ProfilePage, with Person as its main entity and a WebSite relation. The TalonSQU name and verified GitHub profile link match visible content; person and website identifiers are shared across languages, while page title, description and URL are localized. The markup adds no personal contact details, real name, employer, ratings or unverified achievements. The validator requires exact JSON-LD content and rejects duplicate or substituted data and unexpected scripts. CSP is unchanged. Search engine support for the markup does not guarantee a rich result.

## Performance

The P03 baseline build (CI 48302094142) contained 21 files totaling 69,386 bytes. Each language/theme combination now has a raw resource budget: up to 32,000 bytes for HTML, CSS, JS and the hero banner and favicon (5 resources), and up to 45,000 bytes for the full page including six project cards (11 resources). CI run 38 exposed a browser request to the shared host's /favicon.ico in the absence of a local icon. An explicit local SVG favicon uses the brand emblem; the unexpected-resource check is unchanged. Image dimensions are checked against SVGs; the hero has high loading priority, while project cards use lazy loading. The budget excludes the other theme, language page, sitemap, social preview and manifest. Build output reports exact bytes, not network traffic, loading times or Core Web Vitals. CI uses preinstalled Chrome and ChromeDriver without extra packages: four cold browser runs of the local build and four of the published site, both languages, 1440×900 (dark) and 390×844 (light). It records TTFB (responseStart), FCP, LCP when observed, CLS before scrolling when the observer is supported, load time, resource count and Resource Timing bytes. It checks horizontal overflow, all seven SVGs after scrolling and correct theme selection. Network timings and bytes depend on the CI environment; these are neither field metrics from actual visitors nor a physical phone test. Timing thresholds are not enforced; size regressions and browser errors block acceptance. Scenarios disable the browser cache without network throttling; the report records FCP/LCP/CLS coverage separately (MEASURED or NOT_MEASURED) and counts observations out of four. Missing observations are never substituted with zero or reported as measurements; missing FCP still blocks the browser check.

## Accessibility

Targeted WCAG 2.2 checks: normal text contrast of at least 4.5:1, control borders and focus indicator contrast of at least 3:1, sequential keyboard navigation, skip-to-main, descriptive evidence link names, keyboard theme switching, reduced motion and no horizontal overflow at 320 CSS pixels. Primary controls have a minimum height of 44 px. CI checks the computed palettes of both themes, native WebDriver keyboard actions (Tab, Enter, Space), including a trusted click event check when toggling the theme, 320 px reflow, root font enlargement to 200% and text-spacing overrides. These are limited automated checks, not WCAG AA certification: manual screen-reader testing, actual browser zoom and the complete set of criteria remain separate tasks.

## Navigation and theme resilience

CI additionally checks four end-to-end journeys within the existing Chrome sessions. After native theme switching, the emulated system theme changes: the explicit selection must persist across a fresh load and actual language-link navigation, including all seven SVGs and the computed color scheme. CDP then blocks the request for the only executable script, `theme.js`, retaining the saved preference as a negative control. The site must follow the system theme, hide the nonfunctional toggle, display six projects and the main content, and support project fragment navigation and the return language link. The test does not disable WebDriver's JavaScript execution and is not a comprehensive browser-mode, CSP or screen-reader assessment. The existing interface and dependencies remain unchanged.

## Separate mobile network lab

The command `python3 -B scripts/measure_website.py --directory <build-directory> --mobile-lab` performs 12 loopback-only navigations: three cold samples per language and network condition (unthrottled and CDP throttling: 150 ms minimum request latency, 200,000 bytes/s download, 93,750 bytes/s upload). These are configured lab parameters, not a TCP RTT model, Lighthouse score or physical phone test; CPU is not throttled. Condition order alternates and each navigation uses a separate Chrome session. The throttled run verifies the CDP rule ID on the document request, rather than only the configuration call. Reports include measured count, min, median and max for FCP, LCP, CLS, responseStart and load; missing values are never replaced with zero. No timing thresholds are enforced. The separate read-only Mobile network lab workflow runs manually or on PR changes to measurement, build, assets, site or the workflow itself; normal Profile checks remains independent and incurs no additional lab runtime. The lab checks navigation and the hero before scrolling, not full image and accessibility acceptance.

## Checks and deployment

CI builds the site from verified sources in PR and main. The snapshot refresh job receives the exact validated SHA and checks it against main; stale runs stop. After refresh, a separate read-only job obtains the exact final SHA, repeats tests and browser checks when snapshots change, builds the artifact, and reads Pages configuration. Before deployment, it checks that main still matches the final SHA; this check is not an atomic lock against external writes. If Pages is not enabled with GitHub Actions as its source, deployment is skipped with an explicit waiting status. Deployment receives only `pages: write` and `id-token: write`; a separate public check then compares every file byte-for-byte against a fresh build of the same SHA.

Enablement: Settings → Pages → Build and deployment → Source → GitHub Actions. Then Actions → Profile checks → Run workflow → main. [Official instructions](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site). Public address: [developer website](https://talonsqu.github.io/TalonSQU/). First deployment verified by [CI 48175870949](https://github.com/TalonSQU/TalonSQU/actions/runs/48175870949): all 19 files matched the exact source build.

## Deployment diagnostics

After a failed deployment, the separate read-only diagnose-pages job queries the Pages deployment status by workflow GITHUB_SHA (the pinned deploy-pages action uses it as the build version) and compares the public build.json advertised source with the exact artifact source SHA. These SHAs can differ after snapshot refresh. The diagnostic uses only GET, fixed destinations, no redirects and bounded responses; the API token is never sent to Pages. A matching manifest does not prove published bytes or acceptance. The original deployment failure remains blocking; no automatic retry, mutation or success override is introduced. CI 49159451966 failed twice at deployment status despite successful builds; the root cause is unconfirmed. See [issue #36](https://github.com/TalonSQU/TalonSQU/issues/36) and [Pages API](https://docs.github.com/en/rest/pages/pages).

## Acceptance

Verify actual deployment and exact bytes, then both themes, language switch, navigation and narrow-screen layout. Structural and byte checks do not replace browser acceptance. Do not change settings in other repositories or add personal information without separate agreement.
