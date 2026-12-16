# Project ecosystem

[Русский](ECOSYSTEM.md) · **English**

[Portfolio overview](README.en.md) · [Full portfolio](PORTFOLIO.en.md) · [Activity](ACTIVITY.en.md) · [Case studies](CASES.en.md)

Four public projects share an engineering approach while addressing different problems. The map shows thematic membership: arrows represent grouping, not technical dependencies, API calls, or data transfers.

## Engineering directions

```mermaid
graph TD
    A["TalonSQU"]
    B["Engineering tools"]
    C["Applied projects"]
    D["TESSERA"]
    G["YAPLIX"]
    H["tinvest-devkit"]
    I["21%"]
    A --> B
    A --> C
    B --> D
    C --> G
    C --> H
    C --> I
```

## Project roles

**Engineering tools**

| Project | Engineering problem |
| --- | --- |
| [TESSERA](https://github.com/TalonSQU/TESSERA) | Portable Agent Skills: auditing, microversioning, Git/CI, and safe cleanup. Includes [FlowParity](https://github.com/TalonSQU/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/skills/flow-parity/SKILL.md) for functional acceptance. Includes [ScopeAnchor](https://github.com/TalonSQU/TESSERA/blob/1e0c2f5b2f8be987b98b044127e22d3939e3930c/skills/repository-workflow/references/TASK_CONTRACT.md) for task contracts. |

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

The projects are independent. FlowParity is a TESSERA skill; ScopeAnchor is an optional Repository Workflow component. Neither is counted as a separate project. Its inclusion does not establish automatic invocation or mandatory enforcement in a particular agent client. The financial focus shared by tinvest-devkit and 21% does not mean the portal uses a live brokerage API. YAPLIX is a team project; attribution is recorded in its repository. Consult each project's primary sources for its current status and limitations.

[Portfolio overview](README.en.md)
