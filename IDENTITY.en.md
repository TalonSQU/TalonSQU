# Open Source Identity — public project standard

[Русский](IDENTITY.md) · **English**

[Full portfolio](PORTFOLIO.en.md) · [Visual system](assets/README.en.md)

This is the recommended presentation contract for TalonSQU public projects. It does not change licenses, attribution, technology, or governance of independent repositories. Adoption in each project is a separately approved change. Public code visibility alone does not grant permission for unrestricted use.

## 01 / Professional identity

- The first screen shows the project name, a one-sentence purpose, target audience, and a clear route to getting started or an example. Do not promise production readiness, compatibility, or outcomes unsupported by evidence.
- Retain the project name, logo, and distinct style. The TalonSQU brand connects projects without replacing their identity or claiming team contributions.
- For engineering tools, use a compact card or textual title; for applications, an actual interface and brief user journey; for community products, an entry point and community purpose.
- Shared accents: dark theme — `#0C1424`, `#151F32`, `#5CE1E6`, `#B6A1FF`; light — `#F7FAFC`, `#FFFFFF`, `#0B6973`, `#6545C3`. This is a recommended family palette, not a mandatory product recoloring.
- Static SVG without active content, text alternatives, light and dark themes, and narrow-screen checks. Essential information remains textual; no decorative counters or external widgets. When reusing a profile repository card, pin the source commit SHA rather than a mutable branch; verify availability and exact blob.

## 02 / README contract

| Block | Minimum content |
| --- | --- |
| Purpose | What problem the project solves, for whom, and what distinguishes it. |
| Status | Verified version or stage, available functionality, and limitations. A tag, prerelease, GitHub Release, and verified delivery are distinct facts. |
| Quick start | Verified commands with OS, runtime, and permission requirements; a sample without real secrets. If launch is not applicable, explain usage. |
| Demonstration | An actual screenshot, published page, or source example; label synthetic data explicitly. |
| Architecture | Main components and boundaries, linking detailed documentation when needed. |
| Quality | Test command, specific CI or report with version/commit and evidence limits. |
| Security | Access, data handling, and supported vulnerability reporting procedure. |
| Participation | Attribution, team contributions, and how to propose changes. |
| License | Existing usage terms only. If rights are undefined, do not promise unrestricted use or select a license without agreement. |

Adapt the order to the audience. A library prioritizes API and examples, a tool installation and limitations, an application demonstration and launch. Preserve each project's language policy: where a translation exists, maintain reciprocal links and factual equivalence. Do not change an existing project's canonical language for uniformity.

## 03 / New project template

The following is a structural outline, not ready-made claims. Before publishing, replace all explanations with factual content, remove inapplicable sections with justification, and add working links.

```markdown
# Project name

Short purpose and target audience.

Status: verified version or stage.
Limitations: what has not been verified.

## Quick start
Requirements and verified launch or usage instructions.

## Features and demonstration
Main user journey, verified example, and its origin.

## Architecture
Components, responsibility boundaries, and documentation.

## Checks and security
Test commands, evidence, verification limits, and data policy.

## Participation and license
Attribution, contribution, and existing usage terms.
```

GitHub metadata: a short description, a few relevant topics, and a working homepage if available. Do not add fictional links, unverified technology labels, or licenses merely to fill fields.

## 04 / Publication checklist

- [ ] Purpose and current stage match exact public sources.
- [ ] Launch or example is reproducible in the declared environment; unverified aspects are explicitly identified.
- [ ] Documentation, links, language versions, and images are checked; graphics are accessible in both themes and on narrow screens when applicable.
- [ ] Checks and evidence apply to the stated source; CI status does not replace live acceptance.
- [ ] Attribution, license terms, content rights, secrets, and personal data are checked.
- [ ] GitHub metadata matches the purpose; no artificial counters, unnecessary dependencies, or duplicate artifacts.

Applying this checklist does not create a release or replace the project's own release criteria.

## 05 / Current project review

Read-only snapshot on 9 December 2026: six public repositories. Links pin README files at the inspected HEAD; GitHub metadata (description, topics, detected license) reflects the time of inspection, not an immutable commit. Languages are based on root README presence, not translation completeness. Recommendations are not code quality ratings.

| Project and README source | API license | README | Recommended next step |
| --- | --- | --- | --- |
| [TESSERA](https://github.com/TalonSQU/TESSERA/blob/5e416257c1ae477da1ea6e0b701ad577b4b4fd17/README.md) | MIT | RU / EN | No description or topics; retain the catalog and existing identity card. |
| [YAPLIX](https://github.com/TalonSQU/YAPLIX/blob/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/README.md) | — | RU | Retain the product demo and team attribution; clarify licensing and add topics. |
| [tinvest-devkit](https://github.com/TalonSQU/tinvest-devkit/blob/61ceddfcadca58aa9cd246694efac42b4b000ee7/README.md) | Apache-2.0 | EN | Retain the read-only contract and quick start; add topics and assess translation needs. |
| [ScopeAnchor](https://github.com/TalonSQU/TESSERA/blob/1e0c2f5b2f8be987b98b044127e22d3939e3930c/skills/repository-workflow/references/TASK_CONTRACT.md) | MIT | EN / RU | Retain separate skill and CLI instructions; do not substitute examples for activation evidence. |
| FlowParity (historical; now a [TESSERA skill](https://github.com/TalonSQU/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/skills/flow-parity/references/PROVENANCE.md)) | MIT | EN / RU | Preserve permitted journeys and synthetic examples. |
| [21percent](https://github.com/TalonSQU/21percent/blob/320ada313c45a93de0fd5cf951ed21564d593191/README.md) | — | RU | Retain the club identity and portal entry; clarify rights to code and content separately. |

All six trees contain a README, GitHub Actions workflow, and security document (at root or in docs). Four have a root LICENSE and detected license; YAPLIX and 21percent have no root LICENSE/COPYING/NOTICE and the API reported no license. This is a bounded inventory, not a legal review of all materials. Three projects have a second root README; three do not. TESSERA, YAPLIX, and tinvest-devkit had no topics at inspection time; TESSERA also had no GitHub description.

Update, 14 December 2026: the table above is the historical six-repository inventory; the standalone FlowParity repository has been removed. Update, 16 December 2026: ScopeAnchor is integrated into Repository Workflow, and the current showcase has four repositories. On 17 December 2026, the owner confirmed removal of the two standalone repositories; the GitHub API returned HTTP 404 for FlowParity and ScopeAnchor. Other repositories were read but not modified. Recheck their actual state and agree on the scope before adoption.

[Full portfolio](PORTFOLIO.en.md)
