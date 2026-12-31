[Русский](PORTFOLIO.md) · **English**

[Portfolio overview](README.en.md) · [Activity](ACTIVITY.en.md) · [Solutions and results](CASES.en.md) · [Ecosystem](ECOSYSTEM.en.md) · [Demos](SHOWCASE.en.md) · [Project standard](IDENTITY.en.md) · [Research](RESEARCH.en.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/talonsqu-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/talonsqu-light.svg">
  <img src="assets/talonsqu-dark.svg" alt="TalonSQU — profile wordmark" width="100%">
</picture>

# Engineering portfolio

**Software Developer · AI Engineering · Backend · Automation**

I build AI tools, backend applications, and API integrations: automating repeatable processes, connecting services, and delivering verifiable changes. My case studies show the solutions, tests, and verification limits.

**[Discuss a project on VK](https://vk.ru/talonsqu_dev)**

**Professional education:** [DevOps/SRE Engineer · VK Education, 2026](credentials/vk-education-devops-sre-2026.pdf)

Historical cases and pinned evidence below describe the cited revisions. Current source versions and stable releases are maintained in the linked project state table.

**Algorithm First:** deterministic procedures for repeatable operations, AI for research and complex tasks. Acceptance relies on specific evidence and explicitly stated limitations.

**[Current project state](PROJECT-STATUS.en.md)** · [GitHub Releases](ACTIVITY.en.md)

**Navigation:** [Featured projects](#01--featured-projects) · [Other projects](#02--other-public-projects) · [Competencies](#03--engineering-competencies) · [Engineering approach](#04--engineering-principles) · [Statistics](#05--public-portfolio-in-numbers)

---

<table>
  <tr>
    <td width="50%"><a href="https://github.com/TalonSQU/TESSERA"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/tessera-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/tessera-light.svg"><img src="assets/projects/tessera-dark.svg" alt="Repository TESSERA" width="100%"></picture></a></td>
    <td width="50%"><a href="https://github.com/TalonSQU/21percent"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/21percent-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/21percent-light.svg"><img src="assets/projects/21percent-dark.svg" alt="Repository 21%" width="100%"></picture></a></td>
  </tr>
  <tr>
    <td width="50%"><a href="https://github.com/TalonSQU/YAPLIX"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/yaplix-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/yaplix-light.svg"><img src="assets/projects/yaplix-dark.svg" alt="Repository YAPLIX" width="100%"></picture></a></td>
    <td width="50%"><a href="https://github.com/TalonSQU/tinvest-devkit"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/tinvest-devkit-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/tinvest-devkit-light.svg"><img src="assets/projects/tinvest-devkit-dark.svg" alt="Repository tinvest-devkit" width="100%"></picture></a></td>
  </tr>
</table>

Select a card to open its repository. Project details are below.

## 01 / Featured projects

### [TESSERA](https://github.com/TalonSQU/TESSERA) — engineering infrastructure for AI agents

A library of independent Agent Skills for managing the development lifecycle: auditing, microversioning, Git/CI, and safe project cleanup.

- Portable instructions, deterministic scripts, automated checks, and independent skill versioning.
- Catalog snapshot (14 December 2026): seven skills, including [FlowParity](https://github.com/TalonSQU/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/skills/flow-parity/SKILL.md) for permitted user journeys and functional acceptance. Structural validation does not replace actual application testing. [Catalog snapshot](https://github.com/TalonSQU/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/CATALOG.json).
- ScopeAnchor is integrated as an optional [task contract](https://github.com/TalonSQU/TESSERA/blob/1e0c2f5b2f8be987b98b044127e22d3939e3930c/skills/repository-workflow/references/TASK_CONTRACT.md) within Repository Workflow; the original decision-store commands and native activation are not included in this acceptance.
- First immutable public release `v0.1.1` (December 9, 2026): four skills, catalog archive and published SHA-256 metadata. For that release, Guarded Run/Stop, production update/rollback, automatic activation and actual deletion were experimental.
- The documentation records acceptance of the TD17 scenario in Windows Codex CLI; full automatic skill activation has not been verified.
- Catalog packaging, GitHub attestation, and independent SHA-256 verification were confirmed for tag `v0.0.21`. This is historical evidence of delivery for that specific version, not a claim of current release readiness.

`Python` · `Agent Skills` · `GitHub Actions` · `Git`

[Release v0.1.1](https://github.com/TalonSQU/TESSERA/releases/tag/v0.1.1) · [Practical acceptance](https://github.com/TalonSQU/TESSERA/blob/main/docs/AGENT_PILOT.md) · [Reproducible build](https://github.com/TalonSQU/TESSERA/blob/main/docs/TRUSTED_BUILD.md)

### [21%](https://github.com/TalonSQU/21percent) — digital ecosystem for a finance club

An educational platform for the School 21 finance club. Release `v0.2.0` on December 13, 2026 combines SIGNAL ROOM and MAXIMUS: a responsive portal with the club feed, lectures, seven MATRIX tools and OASIS learning scenarios, plus a cloud-hosted Telegram bot on Cloudflare Worker with Mini App navigation. Preparing announcement and outcome drafts does not imply automatic publication.

**v0.2.0 limits:** first cloud release, not version 1.0; ARENA and ZION were outside this release. Live trading, receipt of funds, personalized recommendations, universal access from Russia without a VPN, and full live-form acceptance are not claimed.

[Architecture and module status](https://github.com/TalonSQU/21percent/blob/main/docs/ECOSYSTEM.md) · [Release v0.2.0](https://github.com/TalonSQU/21percent/releases/tag/v0.2.0)

### [YAPLIX](https://github.com/TalonSQU/YAPLIX) — AI-assisted HTML5 game generation

A team project for the 2026 IT Sprint hackathon. My role is **lead developer and integrator**, responsible for architecture, backend, generation workflows, and integration.

- Prompt-based game creation and editing, version history, standalone HTML export, and a LAN Arena for compatible games.
- Project documentation confirms live game generation through Ollama Cloud on Ubuntu Lite. A separate candidate check using an authored game verified saving and reopening a version in SQLite, database integrity, and export of the original HTML bytes. Not all models and devices have been verified.

`TypeScript` · `Node.js` · `Hono` · `SQLite` · `Playwright` · `Canvas/WebGL`

[Candidate verification report](https://github.com/TalonSQU/YAPLIX/blob/main/docs/submission-verification.md) · [Team contributions](https://github.com/TalonSQU/YAPLIX/blob/main/AUTHORS.md)

---

## 02 / Other public projects

### [tinvest-devkit](https://github.com/TalonSQU/tinvest-devkit) — financial API developer tooling

Reusable Python tooling for integrating with the T-Invest API **strictly in read-only mode**.

- Application-owned models for accounts, operations, positions, portfolios, and market data; exact arithmetic with `Decimal`, bounded pagination, and account-scope validation.
- Environment diagnostics (`doctor`), project scaffolding (`new`), and automated tests that do not require access to a real brokerage account.
- CI for commit `61ceddf` confirmed unit tests, dependency consistency, and wheel builds on Windows and Ubuntu (Python 3.11). This is not a live brokerage account verification.

`Python 3.11+` · `T-Invest SDK` · `pytest` · `CLI`

[Security boundaries](https://github.com/TalonSQU/tinvest-devkit/blob/main/docs/SECURITY.md) · [CI results](https://github.com/TalonSQU/tinvest-devkit/actions/runs/41541475722)

---

## 03 / Engineering competencies

I consider technologies in the context of the problems they solve. The examples below are linked to public projects and their technical documentation.

**DevOps/SRE training:** [View VK Education certificate (PDF)](credentials/vk-education-devops-sre-2026.pdf).

| Area | Practical application |
| --- | --- |
| **AI Engineering and automation**<br>Python · Agent Skills · LLM API | AI-agent skills, structured task definition, and controlled content generation. [TESSERA](https://github.com/TalonSQU/TESSERA/blob/main/docs/AGENT_PILOT.md) · [ScopeAnchor](https://github.com/TalonSQU/TESSERA/blob/1e0c2f5b2f8be987b98b044127e22d3939e3930c/skills/repository-workflow/references/TASK_CONTRACT.md) · [YAPLIX](https://github.com/TalonSQU/YAPLIX) |
| **Backend and data storage**<br>TypeScript · Node.js · Hono · REST API · SQL · SQLite | Server APIs, generation pipelines, version storage and reopening saved versions. [YAPLIX architecture](https://github.com/TalonSQU/YAPLIX/blob/main/docs/architecture.md) |
| **Financial integrations**<br>Python · T-Invest SDK · Decimal | Typed models, exact arithmetic, account-scope validation, and read-only access. [tinvest-devkit](https://github.com/TalonSQU/tinvest-devkit) |
| **Testing and UX acceptance**<br>pytest · Playwright · Node.js | Sandboxed browser checks, regression tests, and documented acceptance criteria. [YAPLIX verification](https://github.com/TalonSQU/YAPLIX/blob/main/docs/submission-verification.md) · [FlowParity](https://github.com/TalonSQU/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/skills/flow-parity/SKILL.md) |
| **Interactive applications**<br>JavaScript · HTML5 · Canvas/WebGL | Browser games, standalone HTML export, financial calculators, and learning scenarios. [YAPLIX](https://github.com/TalonSQU/YAPLIX) · [21%](https://github.com/TalonSQU/21percent/blob/main/docs/ECOSYSTEM.md) |
| **Engineering workflows**<br>Git · GitHub Actions · Linux · Bash · CLI | Automated checks, microversioning, reproducible packaging, and installation workflows. [TESSERA build](https://github.com/TalonSQU/TESSERA/blob/main/docs/TRUSTED_BUILD.md) · [YAPLIX](https://github.com/TalonSQU/YAPLIX) |

## 04 / Engineering principles

- **Architecture.** Clear component boundaries, justified technology choices, and minimal necessary complexity.
- **Algorithm First.** Deterministic tools and checks for repeatable operations; AI for research, design, and complex tasks.
- **Evidence-based development.** Actual tests, reproducible results, and clear separation between verified and unverified claims.
- **Security and reliability.** Least privilege, data protection, controlled changes, and documented limitations.

### How I organize development

```mermaid
graph TD
    A["Goal and criteria"]
    B["Architecture and plan"]
    C["Incremental implementation"]
    D["Tests and evidence"]
    E{"Criteria met?"}
    F["Acceptance and publication"]
    G["Diagnosis and correction"]
    A --> B
    B --> C
    C --> D
    D --> E
    E -->|Yes| F
    E -->|No| G
    G --> C
```

I first define the outcome and acceptance criteria, then choose the architecture and divide implementation into small, verifiable steps. When checks reveal a defect, I return to diagnosis and correction. If an external blocker arises, I preserve evidence and resumption conditions; publication follows the applicable acceptance checks.

A practical example of the methodology: [TESSERA — Repository Workflow](https://github.com/TalonSQU/TESSERA/blob/main/skills/repository-workflow/SKILL.md).

I continue to develop my practice in DevOps/SRE, CI/CD, and Linux operations.

---

<!-- public-stats:start -->
## 05 / Public portfolio in numbers

**Projects: 4** · Primary repository language (GitHub): Python: 3 · TypeScript: 1.

| Project | Primary language | Last push (UTC) |
| --- | --- | --- |
| [TESSERA](https://github.com/TalonSQU/TESSERA) | Python | 2026-12-31 |
| [YAPLIX](https://github.com/TalonSQU/YAPLIX) | TypeScript | 2026-12-11 |
| [tinvest-devkit](https://github.com/TalonSQU/tinvest-devkit) | Python | 2026-12-28 |
| [21%](https://github.com/TalonSQU/21percent) | Python | 2026-12-19 |

Source: public GitHub REST API, featured projects only. Refresh checked daily. Push dates refer to repositories, not personal contributions; language is not a skill rating or share of code.
<!-- public-stats:end -->

<!-- project-status:start -->
**Current showcase state**

| Project | Source version | Latest stable release | Source |
| --- | --- | --- | --- |
| [TESSERA](https://github.com/TalonSQU/TESSERA) | 0.2.133 | [v0.2.0](https://github.com/TalonSQU/TESSERA/releases/tag/v0.2.0) · 2026-12-23 | [db330d071b1b](https://github.com/TalonSQU/TESSERA/blob/db330d071b1be6a2cb9cf2090db99cceedfa9753/VERSION) |
| [YAPLIX](https://github.com/TalonSQU/YAPLIX) | 0.0.1 | [v0.0.1](https://github.com/TalonSQU/YAPLIX/releases/tag/v0.0.1) · 2026-10-29 | [77281b158bbf](https://github.com/TalonSQU/YAPLIX/blob/77281b158bbf4ae24098f5f9d24394425bb4521d/package.json) |
| [tinvest-devkit](https://github.com/TalonSQU/tinvest-devkit) | 0.2.19 | [v0.2.0](https://github.com/TalonSQU/tinvest-devkit/releases/tag/v0.2.0) · 2026-12-18 | [ad3ee6e1a9f4](https://github.com/TalonSQU/tinvest-devkit/blob/ad3ee6e1a9f4ee07ff1021aa6eb89199f8a22b11/pyproject.toml) |
| [21%](https://github.com/TalonSQU/21percent) | 0.2.45 | [v0.2.0](https://github.com/TalonSQU/21percent/releases/tag/v0.2.0) · 2026-12-13 | [960a0f10a8aa](https://github.com/TalonSQU/21percent/blob/960a0f10a8aa7e037b54de54baa04aad28d2426f/VERSION) |

<!-- project-status:end -->

---

[Back to portfolio navigation](#engineering-portfolio)

*Only public projects are featured in this portfolio. Implementation details, current status, and attribution are available in the corresponding repositories.*
