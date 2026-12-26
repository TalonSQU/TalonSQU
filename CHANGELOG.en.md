# Changelog

[Русский](CHANGELOG.md) · **English**

[Portfolio](PORTFOLIO.en.md) · [Website architecture](WEBSITE.en.md)

## v0.1.34

- Added daily public project discovery, pinned source versions and stable releases to the portfolio and website. Historical evidence remains explicitly scoped.

## v0.1.33

- Made the DevOps/SRE certificate visible near the top of both profile and portfolio languages and linked it from the competency section.

## v0.1.32

- Added the VK Education DevOps/SRE certificate to the profile and bilingual website. The PDF opens on demand and its checksum is checked during the build.

## v0.1.31

- Added owner-local proxy for OAuth and API and sanitized timeout code. Live acceptance pending.

## v0.1.30

- Added daily local collection and explicit Windows task registration with readiness preflight, current-user execution, no overlapping instances and no existing-task replacement. One read-only 5xx retry without OAuth replay; defer 429 until the next run. UTC date minus four days is a conservative policy, not proof of completeness. Live scheduling and API remain unverified.

## v0.1.29

- Added initial Google system-browser consent: 127.0.0.1 loopback, PKCE S256, state, exact scope and site verification before encrypted persistence. Bing browser flow is not enabled: local redirect and state/PKCE support are unverified. No live OAuth was performed.

## v0.1.28

- Integrated local execution: explicit store provisioning, hidden interactive import of already-issued OAuth credentials, single-host lock, encrypted pre-refresh guard and report persistence. Uncertain refresh blocks replay until explicit reauthorization replacement. Actual initial consent and scheduling remain unverified.

## v0.1.27

- Added Windows private-directory checks and explicitly enabled provisioning with current-user and SYSTEM ACLs, without modifying unsafe existing ACLs. Added Google/Bing OAuth refresh candidates with fixed endpoints, no automatic replay and rotated refresh-token persistence before access-token use. Bing requires separate opt-in and live verification; initial consent, cross-run locking and scheduling remain unconnected.

## v0.1.26

- Added a candidate Windows DPAPI CurrentUser store for OAuth credentials and reports: separate encrypted records, size bounds, path checks and file replacement without plaintext files. Synthetic Windows checks; directory provisioning, ACLs, OAuth and scheduling remain separate stages.

## v0.1.25

- Combined independent Google/Bing 7- and 28-day reports, sitemap/page observations, in-memory retention of the last successful snapshot on failure, explicit STALE state and report age. The 36-hour threshold is a proposed local daily-collection policy, not a provider SLA. Storage, OAuth and scheduling are not connected.

## v0.1.24

- Added read-only sitemap and two-page observations for Google/Bing: exact URLs, separate Google index snapshots and Bing crawl metadata, no index-membership inference from sitemap counts. Synthetic acceptance only; live API and private delivery unverified.

## v0.1.23

- Added an explicitly enabled candidate read-only Google/Bing transport: exact property check before collection, fixed HTTPS endpoints, Bearer header, redirect rejection, bounded JSON and safe diagnostic codes. Automatic retry, OAuth, storage and live access are unverified.

## v0.1.22

- Added the first offline stage of private search statistics collection: exact Google/Bing scope, Google aggregate and Bing daily observation normalization, distinction between empty results, partial coverage and HTTP errors. Synthetic tests only; authorization, transport, storage and scheduling are not implemented.

## v0.1.21

- Aligned the public-project count in both maintenance guides and recorded the owner-confirmed removal of standalone FlowParity and ScopeAnchor (GitHub API HTTP 404). Historical evidence and the current website implementation remain unchanged.

## v0.1.20

- Moved ScopeAnchor into the TESSERA presentation as a Repository Workflow task-contract component; reduced the showcase to four independent projects and aligned source links, statistics, site and regression checks. Original Git history backed up and restored independently; native activation remains unverified.

## v0.1.19

- Added the owner-supplied public Bing Webmaster Tools verification meta tag to both language pages, retaining the Google tag and strict validation of both. Bing ownership, indexing and API access require separate confirmation.

## v0.1.18

- Added an observation of published sitemap.xml MIME type after verifying HTTP 200 and exact bytes. Sitemap contents and acceptance conditions are unchanged; Googlebot access is verified separately.

## v0.1.17

- Added the owner-supplied Google Search Console verification meta tag to both language pages, with strict value, count and placement checks. Ownership verification and indexing require separate confirmation.

## v0.1.16

- Added bounded request-path context for aborted loopback response writes while preserving the original exception and checks. Corrected the SVG count in the Russian journey documentation.

## v0.1.15

- Added public absence checks for the two retired FlowParity SVGs: HTTP 404/410 only, no redirects, existing bounded retries and negative tests.

## v0.1.14

- Moved FlowParity into the TESSERA presentation, reduced the showcase to five standalone projects, updated bilingual documentation, snapshots, builder and checks, and removed two obsolete SVG cards. Preserved historical release evidence.

## v0.1.13

- Added exact-byte and MIME verification of the canonical homepage, retaining all 22 file checks and bounded retries. Added negative HTTP verification scenarios.

## v0.1.12

- Extended TESSERA and TalonSQU case studies with dated evidence of tool execution, budget optimization and Pages diagnostics. Preserved historical results and bilingual parity.

## v0.1.11

- Reduced raw JSON-LD size with UTF-8 while retaining data and HTML escaping. Added a precommit build gate for automatic snapshots and regression tests for normal and over-budget release feeds. Preserved visuals, CSP and dependencies.

## v0.1.10

- Added the owner-confirmed VK business inquiry channel to the site and RU/EN README, PORTFOLIO and CASES. Kept three hero actions, moved GitHub to the footer, and added exact URL and keyboard focus checks. No forms, analytics, new dependencies or external resources.

## v0.1.9

- Added task-oriented navigation to five engineering cases and a return-to-top link in both languages. Added checks against existing headings without changing evidence, external URLs or site structure.

## v0.1.8

- Made the portfolio introduction more concrete and added a direct path to solutions and results from the first screen while retaining project and GitHub links. Synchronized both languages and added route checks; no unconfirmed contact was published.

## v0.1.7

- Added a separate read-only workflow to observe existing Pages deployments without manufacturing a failure, with an explicit SHA pair for manual runs and a scoped PR run. Preserved regular CI and release admission.

## v0.1.6

- Added 16 actual CSP enforcement checks across four loopback Chrome scenarios and three regression tests for evidence validation. Preserved the existing policy, public build and stack.

## v0.1.5

- Added a check for the unchanged CSP and its placement, rejected meta redirects and inline style elements. Added negative scenarios for both languages; visual design, browser policy and dependencies are unchanged.

## v0.1.4

- Added end-to-end coverage of persisted theme selection across reload and language switching, and navigation/system-theme fallback when `theme.js` is unavailable. Added three regression tests; visual design and dependencies unchanged.

## v0.1.3

- Added a separate mobile network lab: 12 repeated cold-cache navigations comparing two conditions, verifying the CDP network rule and reporting observation coverage, min, median and max. Preserved normal CI and the dependency-free stack.

## v0.1.2

- Fixed lab FCP/LCP/CLS coverage: unavailable CLS observations are no longer substituted with zero; reports distinguish measured and missing values, show coverage across four scenarios and identify cache/network conditions. Added regression checks without speed thresholds or new dependencies.
- Recorded the microversion policy: meaningful PATCH increments without automatic tags or GitHub Releases.

## v0.1.1

- Updated the 21% platform to reflect its published v0.2.0 cloud release and promoted it into the flagship group (TESSERA, 21%, YAPLIX); synchronized the bilingual profile, project grid, and website. tinvest-devkit remains in the portfolio.
- Added a regression test for flagship order and card identity; aligned validated accessibility labels with display order and added a negative test for swapped labels.

- Updated TESSERA's flagship description with the first immutable public release v0.1.1; preserved historical evidence and explicit verification boundaries.

- Added an engineering case study on the controlled 21% v0.2.0 cloud release with exact acceptance evidence and scope limits.

- Added bounded read-only diagnostics for failed Pages deployments, distinguishing workflow and artifact source SHAs without changing deployment acceptance.
- Updated release admission: exactly five successful required jobs and one skipped failure-only diagnostic; reject extra, missing, duplicate or incomplete jobs.

Historical acceptance of the preceding source: [CI run 55](https://github.com/TalonSQU/TalonSQU/actions/runs/49161754532). The final 0.1.1 source passed [CI run 57](https://github.com/TalonSQU/TalonSQU/actions/runs/49163207880); the owner accepted the visual design on 14 December 2026 in issue #39. Separate release publication was deferred.

## v0.1.0

The first stable release of the TalonSQU personal engineering portfolio.

- Public profile and bilingual static showcase of six projects, four engineering case studies, documented research, demonstrations and competency map.
- Branded light and dark themes, responsive layout, technical SEO, social preview, structured data and favicon.
- Deterministic build with no third-party runtime dependencies, resource budgets, published-byte verification and targeted browser accessibility checks.
- Automated public snapshot refresh and CI with exact source SHA validation.
- Reproducible website ZIP, SHA-256 checksum and a separate build provenance procedure. Ordinary pushes do not publish GitHub Releases.

The original scope was accepted by the owner; historical [CI run 44](https://github.com/TalonSQU/TalonSQU/actions/runs/48359572541) confirmed 94 tests and 22 published files. Release requires a separate successful CI for the exact release source and artifact verification. Full WCAG AA conformance, field metrics, indexing and social preview rendering are not claimed.
