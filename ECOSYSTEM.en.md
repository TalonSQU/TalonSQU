# Project ecosystem

[Русский](ECOSYSTEM.md) · **English**

[Portfolio overview](README.en.md) · [Full portfolio](PORTFOLIO.en.md) · [Activity](ACTIVITY.en.md) · [Case studies](CASES.en.md)

Six public projects share an engineering approach while addressing different problems. The map shows thematic membership: arrows represent grouping, not technical dependencies, API calls, or data transfers.

## Engineering directions

```mermaid
graph TD
    A["TalonSQU"]
    B["Engineering tools"]
    C["Applied projects"]
    D["TESSERA"]
    E["ScopeAnchor"]
    F["FlowParity"]
    G["YAPLIX"]
    H["tinvest-devkit"]
    I["21%"]
    A --> B
    A --> C
    B --> D
    B --> E
    B --> F
    C --> G
    C --> H
    C --> I
```

## Project roles

**Engineering tools**

| Project | Engineering problem |
| --- | --- |
| [TESSERA](https://github.com/TalonSQU/TESSERA) | Portable Agent Skills: auditing, microversioning, Git/CI, and safe cleanup. |
| [ScopeAnchor](https://github.com/TalonSQU/ScopeAnchor) | Formalizing goals, task scope, acceptance criteria, and stop conditions. |
| [FlowParity](https://github.com/TalonSQU/FlowParity) | Functional analysis, user journeys, and recording UX acceptance evidence. |

**Applied projects**

| Project | Engineering problem |
| --- | --- |
| [YAPLIX](https://github.com/TalonSQU/YAPLIX) | AI-assisted HTML5 game generation, isolated verification, and version storage. |
| [tinvest-devkit](https://github.com/TalonSQU/tinvest-devkit) | Reusable read-only financial API client, account-scope validation, and bounded pagination. |
| [21%](https://github.com/TalonSQU/21percent) | Finance club educational platform: SIGNAL ROOM, cloud-hosted MAXIMUS Telegram bot, MATRIX and OASIS; ARENA and ZION are planned ([v0.2.0](https://github.com/TalonSQU/21percent/releases/tag/v0.2.0)). |

## Shared engineering approach

- **Algorithm First:** deterministic procedures for repeatable operations, AI for research and complex tasks.
- **Controlled scope:** explicit goals, responsibility boundaries, and acceptance criteria.
- **Evidence-based development:** verifiable outcomes, reproducible builds, and documented limitations.
- **Security:** least privilege, data isolation, and controlled changes.

These principles describe a professional approach, not a claim that every project fully implements every listed practice. Specific verified outcomes are documented in the [engineering case studies](CASES.en.md).

## Map boundaries

The projects are independent. Thematic proximity between TESSERA, ScopeAnchor, and FlowParity does not establish joint skill execution, automatic invocation, or mandatory enforcement in a particular agent client. The financial focus shared by tinvest-devkit and 21% does not mean the portal uses a live brokerage API. YAPLIX is a team project; attribution is recorded in its repository. Consult each project's primary sources for its current status and limitations.

[Portfolio overview](README.en.md)
