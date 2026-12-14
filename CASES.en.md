# Engineering case studies

[Русский](CASES.md) · **English**

[Portfolio overview](README.en.md) · [Full portfolio](PORTFOLIO.en.md) · [Engineering activity](ACTIVITY.en.md) · [Ecosystem](ECOSYSTEM.en.md) · [Demos](SHOWCASE.en.md)

Five examples of engineering decisions: problem, approach, observed outcome, and evidence boundaries. Documentation links are pinned to specific commits; results apply to the stated checks, not automatically to current versions.

**Find a case relevant to your task:**

- [Controlled AI agents and skill delivery](#tessera--reproducible-delivery-of-ai-agent-skills)
- [Cloud portal and Telegram bot](#21--controlled-cloud-release-of-signal-room-and-maximus)
- [Game generation, storage and export](#yaplix--verifiable-game-generation-and-storage)
- [Safe financial API integration](#tinvest-devkit--safe-financial-api-client)
- [Fast static site and verifiable publication](#talonsqu--reproducible-engineering-portfolio-publication)

## TESSERA — reproducible delivery of AI-agent skills

**Problem.** Automated agents need controlled task scope; installing a skill does not demonstrate its actual use. The delivered catalog must be independently verifiable outside the agent environment.

**Approach.** PR verification is separated from a dedicated signing build on an annotated tag. The version, main ancestry, and repeatable ZIP build are checked; OIDC and attestation permissions are restricted to the signing job. Following a Python cache incident, bytecode writes were disabled and a post-test rebuild was added without weakening the gate.

**Outcome.** The signing build for tag `v0.0.21` succeeded on 24 November 2026. The report records independent SHA-256 verification of the 105,849-byte ZIP and verification of 17 manifest files; the owner confirmed attestation verification through GitHub CLI. Separately, the TD17 Windows Codex CLI pilot was accepted with positive and negative Stop protocol observations.

**Limits.** An attested build of a specific tag is not a product release. Full automatic skill activation, mandatory execution across clients, and Project Cleanup have not been accepted. Stop evidence applies to gate 0.0.9; the changed gate requires targeted verification.

[Trusted build architecture and report](https://github.com/TalonSQU/TESSERA/blob/6ca0673fe7929b58ee33fdb2b2502db8169edf66/docs/TRUSTED_BUILD.md) · [Actual CI](https://github.com/TalonSQU/TESSERA/actions/runs/45348928593) · [Pilot record](https://github.com/TalonSQU/TESSERA/blob/6ca0673fe7929b58ee33fdb2b2502db8169edf66/docs/AGENT_PILOT.md)

**Practical application — 14 December 2026.** Explicitly ran the original TESSERA `next_version.py` for this portfolio's transition from 0.1.11 to 0.1.12. Verified Git blob SHA `193dad05b6d78170bbd98eea65497e01d213eedc` before execution; work mode returned 0.1.12 without modifying the repository. This demonstrates explicit use of one tool in an isolated environment, not automatic skill activation or readiness of the entire catalog. [Exact script version](https://github.com/TalonSQU/TESSERA/blob/037e9c6231a7d05ba8606fabbf8a9da45930562d/skills/microversion-release/scripts/next_version.py).

## 21% — controlled cloud release of SIGNAL ROOM and MAXIMUS

**Problem.** The educational platform and Telegram bot must operate without the organizer's computer running continuously. Updating the cloud handler must not automatically change the webhook or publish unverified materials.

**Approach.** SIGNAL ROOM and the Mini App are hosted on GitHub Pages; Telegram sends HTTPS updates to a Cloudflare Worker. Shared command logic uses the release registry. A SQLite Durable Object records a claim before sending a response, limiting retries without guaranteeing delivery. Webhook registration, staging, activation and independent readback are separated; release publication requires a dedicated gate on the exact commit and owner confirmation of release scope, user testing and privacy review.

**Observed outcome.** Live stage, live activate and Release 0.2.0 acceptance succeeded for exact commit `f7ae11f`. The latter run independently verified webhook configuration, portal bytes and the active cloud version; it separately recorded owner attestation of /start, /help, the feed, Mini App and operation with the PC switched off. v0.2.0 was published on December 13, 2026.

**Limits.** Owner attestation is not an independent client test by the author of this portfolio. Access from Russia without a VPN is unverified; live event forms, general automatic rollout and fully verified rollback after webhook registration are not claimed. Retries are bounded, but exactly-once delivery is not guaranteed. ARENA and ZION remain planned; live trading, payments and personalized investment advice are outside this release.

[Architecture](https://github.com/TalonSQU/21percent/blob/f7ae11f0a916d169c7cacb85ae5fd2d8d8dcdfe7/docs/MAXIMUS_CLOUD.md) · [Acceptance procedure](https://github.com/TalonSQU/21percent/blob/f7ae11f0a916d169c7cacb85ae5fd2d8d8dcdfe7/docs/RELEASE_020_ACCEPTANCE.md) · [Live stage](https://github.com/TalonSQU/21percent/actions/runs/49076628974) · [Live activate](https://github.com/TalonSQU/21percent/actions/runs/49078588904) · [Acceptance](https://github.com/TalonSQU/21percent/actions/runs/49080462297) · [Release v0.2.0](https://github.com/TalonSQU/21percent/releases/tag/v0.2.0)

## YAPLIX — verifiable game generation and storage

**Problem.** LLM-assisted HTML5 game generation requires more than a working interface: results must be checked safely, versions retained, and standalone export supported.

**Approach.** A TypeScript/Node.js backend separates generation, HTML checks, and isolated browser execution. It uses CSP, a sandboxed iframe, Chromium, and transactional SQLite storage. On failed verification, the original version is retained. My role in the team project is lead developer and integrator; team attribution is recorded in AUTHORS.

**Outcome.** The README documents live game generation through Ollama Cloud. A separate candidate check with authored Canvas 2D HTML passed at 320, 390, and 844 px; reopening SQLite and exporting HTML returned the original bytes, and SQLite integrity was confirmed. The report records 32/32 targeted tests and 19/19 Python tests in an independent checkout.

**Limits.** The authored HTML used in the storage check is not a live inference result. Positive WebGL scenarios exceeded the time limit; compatibility across all models, devices, and WebGL remains unverified. Candidate checks do not automatically apply to the earlier installed package.

[Architecture](https://github.com/TalonSQU/YAPLIX/blob/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/docs/architecture.md) · [Verification report](https://github.com/TalonSQU/YAPLIX/blob/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/docs/submission-verification.md) · [Generation demonstration](https://github.com/TalonSQU/YAPLIX/blob/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/README.md) · [Attribution](https://github.com/TalonSQU/YAPLIX/blob/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/AUTHORS.md)

## tinvest-devkit — safe financial API client

**Problem.** Financial data requires exact arithmetic, brokerage account isolation, and bounded requests. A wrong account identifier or unbounded pagination must not silently return incorrect results.

**Approach.** The Python client implements a read-only contract, `Decimal`, account-scope validation, and bounded pagination. Repeated cursors or exceeded bounds raise errors rather than returning incomplete results. CLI commands `doctor` and `new` simplify diagnostics and scaffolding; scaffolding does not create a real .env or copy tokens.

**Outcome.** CI for commit `61ceddf` on 2 November 2026 confirmed unit tests, dependency consistency, and wheel builds on Windows and Ubuntu (Python 3.11). Client tests include negative cases for account-scope mismatch and repeated cursors.

**Limits.** These checks are not live brokerage account, trading, or investment return tests. The tooling is intended for data reads.

[Tooling overview](https://github.com/TalonSQU/tinvest-devkit/blob/61ceddfcadca58aa9cd246694efac42b4b000ee7/README.md) · [Security boundaries](https://github.com/TalonSQU/tinvest-devkit/blob/61ceddfcadca58aa9cd246694efac42b4b000ee7/docs/SECURITY.md) · [Client tests](https://github.com/TalonSQU/tinvest-devkit/blob/61ceddfcadca58aa9cd246694efac42b4b000ee7/tests/test_client.py) · [Actual CI](https://github.com/TalonSQU/tinvest-devkit/actions/runs/41541475722)


## TalonSQU — reproducible engineering portfolio publication

**Problem.** A bilingual public profile must preserve documentation consistency, verifiable claims, predictable page size, and accessibility after data or code changes. A successful build alone does not establish correct public deployment.

**Approach.** A Python standard-library generator assembles static HTML pages from validated snapshots, uses local CSS, JS, and SVG, and creates a SHA-256 manifest. GitHub Actions separates validation, snapshot refresh, build, Pages deployment, and independent comparison of published bytes. Chrome measurements check actual loading, theme selection, keyboard use, and narrow-screen layout. Resource budgets are tracked separately from network measurements.

**Outcome.** On 9 December 2026, run 42 for commit `1d3061f` succeeded. The data below apply to this specific run.

| Check | Result |
| --- | --- |
| Unit tests | 92/92 |
| Published files, exact match | 22/22 |
| Entire artifact (both languages and themes) | 72,311 bytes |
| Critical resources RU / EN | 30,258 / 26,477 bytes |
| Full page RU / EN | 38,473 / 34,692 bytes |
| Browser loading and image checks | 4/4 local, 4/4 public |
| Targeted accessibility checks | 4/4 local, 4/4 public |

**Negative results.** Run 38 detected Chrome requesting the shared host's favicon; a local SVG favicon and MIME-type verification resolved the defect in run 39. Run 40 did not establish theme-switch activation through low-level keyboard events; run 41 confirmed the corrected test using native WebDriver actions and a trusted click event. Checks were not disabled.

**Limits.** Sizes are raw bytes of selected resources, not network transfer. Four public measurements in a single CI environment do not establish a speedup, field Core Web Vitals, or physical phone operation. Targeted automated checks do not establish full WCAG AA conformance. Indexing and social preview rendering have not been accepted. The test count applies to the recorded SHA, not future versions.

[Architecture and limitations (RU)](https://github.com/TalonSQU/TalonSQU/blob/1d3061f31d40fda6a3a7d10325d2fd167b5c412f/WEBSITE.md) · [EN](https://github.com/TalonSQU/TalonSQU/blob/1d3061f31d40fda6a3a7d10325d2fd167b5c412f/WEBSITE.en.md) · [CI run 42](https://github.com/TalonSQU/TalonSQU/actions/runs/48340388580) · [Failure 38](https://github.com/TalonSQU/TalonSQU/actions/runs/48309347040) · [Fix 39](https://github.com/TalonSQU/TalonSQU/actions/runs/48315057080) · [Failure 40](https://github.com/TalonSQU/TalonSQU/actions/runs/48317589751) · [Fix 41](https://github.com/TalonSQU/TalonSQU/actions/runs/48338970046)

**Follow-up — 14 December 2026, version 0.1.11.** After adding the business contact and obtaining owner acceptance, added a website budget check before refreshed snapshots are automatically committed to main, and reduced JSON-LD size without changing its data. Compared raw sizes in 0.1.10 and 0.1.11: entire site 73,909 → 73,063 bytes (−846); RU critical payload 31,140 → 30,297 bytes (−843), headroom 860 → 1,703 bytes under the unchanged 32,000-byte limit. Exact commit `14ce512dc750976e68fc8fe6f2eb448ef4cb98f1` passed 131 tests, 22/22 public file checks and 16/16 loopback CSP enforcement probes; the separate candidate mobile lab passed 12/12 navigations. Manual diagnostics returned Pages `succeed` and `SOURCE_MATCH`, closing the recovery incident. The historical failure's root cause remains unknown. Tested budget overflow using a disposable candidate; did not manufacture a production failure. These are lab metrics, not measured conversion growth or real visitor speed.

[0.1.11 CI](https://github.com/TalonSQU/TalonSQU/actions/runs/49245522275) · [Mobile lab](https://github.com/TalonSQU/TalonSQU/actions/runs/49245392497) · [Manual diagnostics](https://github.com/TalonSQU/TalonSQU/actions/runs/49256416601) · [Optimization acceptance](https://github.com/TalonSQU/TalonSQU/issues/51)

[Discuss a project on VK](https://vk.ru/talonsqu_dev) · [Back to case index](#engineering-case-studies) · [Portfolio overview](README.en.md)
