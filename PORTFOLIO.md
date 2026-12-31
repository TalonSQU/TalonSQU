**Русский** · [English](PORTFOLIO.en.md)

[Краткое портфолио](README.md) · [Активность](ACTIVITY.md) · [Решения и результаты](CASES.md) · [Экосистема](ECOSYSTEM.md) · [Демонстрации](SHOWCASE.md) · [Стандарт проектов](IDENTITY.md) · [Исследования](RESEARCH.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/talonsqu-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/talonsqu-light.svg">
  <img src="assets/talonsqu-dark.svg" alt="TalonSQU — фирменный знак профиля" width="100%">
</picture>

# Инженерное портфолио

**Разработчик ПО · AI Engineering · Backend · Automation**

Разрабатываю AI-инструменты, серверные приложения и API-интеграции: автоматизирую повторяемые процессы, связываю сервисы и довожу изменения до проверяемого результата. В кейсах показываю решения, тесты и границы проверки.

**[Обсудить проект в ВК](https://vk.ru/talonsqu_dev)**

**Профессиональное обучение:** [DevOps/SRE-инженер · VK Education, 2026](credentials/vk-education-devops-sre-2026.pdf)

Кейсы и закреплённые доказательства ниже описывают указанные ревизии. Текущие версии исходников и стабильные релизы обновляются в таблице состояния проектов по ссылке выше.

**Algorithm First:** детерминированные процедуры для повторяемых операций, AI — для исследования и сложных задач. Приёмка опирается на конкретные доказательства и явно обозначенные ограничения.

**[Актуальное состояние проектов](PROJECT-STATUS.md)** · [Релизы GitHub](ACTIVITY.md)

**Навигация:** [Ключевые проекты](#01--ключевые-проекты) · [Другие проекты](#02--другие-публичные-проекты) · [Компетенции](#03--инженерные-компетенции) · [Инженерный подход](#04--инженерные-принципы) · [Статистика](#05--публичное-портфолио-в-цифрах)

---

<table>
  <tr>
    <td width="50%"><a href="https://github.com/TalonSQU/TESSERA"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/tessera-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/tessera-light.svg"><img src="assets/projects/tessera-dark.svg" alt="Репозиторий TESSERA" width="100%"></picture></a></td>
    <td width="50%"><a href="https://github.com/TalonSQU/21percent"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/21percent-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/21percent-light.svg"><img src="assets/projects/21percent-dark.svg" alt="Репозиторий 21%" width="100%"></picture></a></td>
  </tr>
  <tr>
    <td width="50%"><a href="https://github.com/TalonSQU/YAPLIX"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/yaplix-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/yaplix-light.svg"><img src="assets/projects/yaplix-dark.svg" alt="Репозиторий YAPLIX" width="100%"></picture></a></td>
    <td width="50%"><a href="https://github.com/TalonSQU/tinvest-devkit"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/tinvest-devkit-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/tinvest-devkit-light.svg"><img src="assets/projects/tinvest-devkit-dark.svg" alt="Репозиторий tinvest-devkit" width="100%"></picture></a></td>
  </tr>
</table>

Выберите карточку, чтобы открыть репозиторий. Подробнее о проектах — ниже.

## 01 / Ключевые проекты

### [TESSERA](https://github.com/TalonSQU/TESSERA) — инженерная инфраструктура для AI-агентов

Библиотека независимых Agent Skills для управления жизненным циклом разработки: аудит, микроверсионирование, Git/CI и безопасная очистка проектов.

- Переносимые инструкции, алгоритмические скрипты, автоматизированные проверки и независимое версионирование навыков.
- Снимок каталога (14.12.2026): семь навыков, включая [FlowParity](https://github.com/TalonSQU/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/skills/flow-parity/SKILL.md) для разрешённых пользовательских сценариев и функциональной приёмки. Структурная проверка не заменяет тестирование приложения. [Снимок каталога](https://github.com/TalonSQU/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/CATALOG.json).
- ScopeAnchor интегрирован как опциональный [контракт задачи](https://github.com/TalonSQU/TESSERA/blob/1e0c2f5b2f8be987b98b044127e22d3939e3930c/skills/repository-workflow/references/TASK_CONTRACT.md) внутри Repository Workflow; прежние команды реестра решений и нативная активация не входят в эту приёмку.
- Первый неизменяемый публичный релиз `v0.1.1` (9 декабря 2026 года): четыре навыка, архив каталога и опубликованные метаданные SHA-256. Guarded Run/Stop, production update/rollback, автоматическая активация и реальное удаление остаются экспериментальными.
- В документации зафиксирована приёмка сценария TD17 в Windows Codex CLI; полная автоматическая активация навыков не подтверждена.
- Для тега `v0.0.21` подтверждены сборка каталога, GitHub attestation и независимая проверка SHA-256. Это историческое доказательство поставки конкретной версии, а не заявление о готовности текущего релиза.

`Python` · `Agent Skills` · `GitHub Actions` · `Git`

[Релиз v0.1.1](https://github.com/TalonSQU/TESSERA/releases/tag/v0.1.1) · [Практическая приёмка](https://github.com/TalonSQU/TESSERA/blob/main/docs/AGENT_PILOT.md) · [Воспроизводимая сборка](https://github.com/TalonSQU/TESSERA/blob/main/docs/TRUSTED_BUILD.md)

### [21%](https://github.com/TalonSQU/21percent) — цифровая экосистема финансового клуба

Образовательная платформа финансового клуба Школы 21. Выпуск `v0.2.0` от 13 декабря 2026 года объединяет SIGNAL ROOM и MAXIMUS: адаптивный портал с лентой, лекциями, семью инструментами MATRIX и учебными сценариями OASIS, а также облачный Telegram-бот на Cloudflare Worker с переходами в Mini App. Подготовка черновиков анонсов и итогов не означает автоматическую публикацию.

**Границы выпуска v0.2.0:** первый облачный выпуск, не версия 1.0; ARENA и ZION в него не входили. Реальные сделки, приём средств, персональные рекомендации, универсальная доступность из РФ без VPN и полная приёмка живых форм не заявлены.

[Архитектура и статус модулей](https://github.com/TalonSQU/21percent/blob/main/docs/ECOSYSTEM.md) · [Релиз v0.2.0](https://github.com/TalonSQU/21percent/releases/tag/v0.2.0)

### [YAPLIX](https://github.com/TalonSQU/YAPLIX) — генерация HTML5-игр с помощью ИИ

Командный проект хакатона «ИТ-спринт 2026». Моя роль — **основной разработчик и интегратор**: архитектура, серверная часть, генерация и интеграция изменений.

- Создание и редактирование игр по текстовому запросу, история версий, автономный HTML-экспорт и локальная Арена для совместимых игр.
- Документация подтверждает реальную генерацию игры через Ollama Cloud на Ubuntu Lite. Отдельная проверка кандидата на авторской игре подтвердила сохранение и повторное открытие версии в SQLite, целостность базы и экспорт исходных байтов HTML. Все модели и устройства не проверены.

`TypeScript` · `Node.js` · `Hono` · `SQLite` · `Playwright` · `Canvas/WebGL`

[Отчёт о проверках кандидата](https://github.com/TalonSQU/YAPLIX/blob/main/docs/submission-verification.md) · [Вклад команды](https://github.com/TalonSQU/YAPLIX/blob/main/AUTHORS.md)

---

## 02 / Другие публичные проекты

### [tinvest-devkit](https://github.com/TalonSQU/tinvest-devkit) — инструменты для финансовых API

Переиспользуемый Python-инструментарий для интеграции с T-Invest API **строго в режиме чтения**.

- Собственные модели счетов, операций, позиций, портфелей и рыночных данных; точные вычисления с `Decimal`, контролируемая пагинация и проверка области счёта.
- Диагностика окружения (`doctor`), создание проектов (`new`) и автоматизированные тесты без обязательного доступа к реальному брокерскому счёту.
- CI для коммита `61ceddf` подтвердил модульные тесты, согласованность зависимостей и сборку wheel на Windows и Ubuntu (Python 3.11). Это не проверка реального брокерского счёта.

`Python 3.11+` · `T-Invest SDK` · `pytest` · `CLI`

[Границы безопасности](https://github.com/TalonSQU/tinvest-devkit/blob/main/docs/SECURITY.md) · [Результаты CI](https://github.com/TalonSQU/tinvest-devkit/actions/runs/41541475722)

---

## 03 / Инженерные компетенции

Технологии рассматриваю в контексте задач, которые они решают. Примеры ниже связаны с публичными проектами и их технической документацией.

**Обучение DevOps/SRE:** [Открыть сертификат VK Education (PDF)](credentials/vk-education-devops-sre-2026.pdf).

| Направление | Практическое применение |
| --- | --- |
| **AI Engineering и автоматизация**<br>Python · Agent Skills · LLM API | Навыки для AI-агентов, формализация задач и управляемая генерация контента. [TESSERA](https://github.com/TalonSQU/TESSERA/blob/main/docs/AGENT_PILOT.md) · [ScopeAnchor](https://github.com/TalonSQU/TESSERA/blob/1e0c2f5b2f8be987b98b044127e22d3939e3930c/skills/repository-workflow/references/TASK_CONTRACT.md) · [YAPLIX](https://github.com/TalonSQU/YAPLIX) |
| **Backend и хранение данных**<br>TypeScript · Node.js · Hono · REST API · SQL · SQLite | Серверные API, конвейер генерации, хранение и повторное открытие версий. [Архитектура YAPLIX](https://github.com/TalonSQU/YAPLIX/blob/main/docs/architecture.md) |
| **Финансовые интеграции**<br>Python · T-Invest SDK · Decimal | Типизированные модели, точная арифметика, проверка области счёта и доступ только для чтения. [tinvest-devkit](https://github.com/TalonSQU/tinvest-devkit) |
| **Тестирование и UX-приёмка**<br>pytest · Playwright · Node.js | Изолированные браузерные проверки, регрессионные тесты и фиксация критериев приёмки. [Проверки YAPLIX](https://github.com/TalonSQU/YAPLIX/blob/main/docs/submission-verification.md) · [FlowParity](https://github.com/TalonSQU/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/skills/flow-parity/SKILL.md) |
| **Интерактивные приложения**<br>JavaScript · HTML5 · Canvas/WebGL | Браузерные игры, автономный HTML-экспорт, финансовые калькуляторы и учебные сценарии. [YAPLIX](https://github.com/TalonSQU/YAPLIX) · [21%](https://github.com/TalonSQU/21percent/blob/main/docs/ECOSYSTEM.md) |
| **Инженерные процессы**<br>Git · GitHub Actions · Linux · Bash · CLI | Автоматизированные проверки, микроверсионирование, воспроизводимая упаковка и сценарии установки. [Сборка TESSERA](https://github.com/TalonSQU/TESSERA/blob/main/docs/TRUSTED_BUILD.md) · [YAPLIX](https://github.com/TalonSQU/YAPLIX) |

## 04 / Инженерные принципы

- **Архитектура.** Понятные границы компонентов, обоснованный выбор технологий, минимально необходимая сложность.
- **Algorithm First.** Детерминированные инструменты и проверки для повторяемых операций; ИИ для исследования, проектирования и сложных задач.
- **Доказательная разработка.** Фактические тесты, воспроизводимые результаты и явное разделение подтверждённого и непроверенного.
- **Безопасность и надёжность.** Минимальные полномочия, защита данных, контролируемые изменения и документированные ограничения.

### Как я организую разработку

```mermaid
graph TD
    A["Цель и критерии"]
    B["Архитектура и план"]
    C["Реализация малым шагом"]
    D["Тесты и доказательства"]
    E{"Критерии выполнены?"}
    F["Приёмка и публикация"]
    G["Диагностика и исправление"]
    A --> B
    B --> C
    C --> D
    D --> E
    E -->|Да| F
    E -->|Нет| G
    G --> C
```

Сначала определяю результат и критерии приёмки, затем выбираю архитектуру и разбиваю реализацию на небольшие проверяемые шаги. Если проверки выявляют дефект, возвращаюсь к диагностике и исправлению. При внешнем блокере сохраняю доказательства и условия возобновления; публикация возможна только после применимой приёмки.

Практический пример методологии: [TESSERA — Repository Workflow](https://github.com/TalonSQU/TESSERA/blob/main/skills/repository-workflow/SKILL.md).

Развиваю практику DevOps/SRE, CI/CD и эксплуатации Linux.

---

<!-- public-stats:start -->
## 05 / Публичное портфолио в цифрах

**Проектов: 4** · Основной язык репозитория (GitHub): Python: 3 · TypeScript: 1.

| Проект | Основной язык | Последний push (UTC) |
| --- | --- | --- |
| [TESSERA](https://github.com/TalonSQU/TESSERA) | Python | 2026-12-31 |
| [YAPLIX](https://github.com/TalonSQU/YAPLIX) | TypeScript | 2026-12-11 |
| [tinvest-devkit](https://github.com/TalonSQU/tinvest-devkit) | Python | 2026-12-28 |
| [21%](https://github.com/TalonSQU/21percent) | Python | 2026-12-19 |

Источник: публичный GitHub REST API, только проекты витрины. Обновление проверяется ежедневно. Дата push относится к репозиторию, а не к личному вкладу; язык не является оценкой навыка или долей кода.
<!-- public-stats:end -->

<!-- project-status:start -->
**Текущее состояние витрины**

| Проект | Версия исходников | Последний стабильный релиз | Источник |
| --- | --- | --- | --- |
| [TESSERA](https://github.com/TalonSQU/TESSERA) | 0.2.133 | [v0.2.0](https://github.com/TalonSQU/TESSERA/releases/tag/v0.2.0) · 2026-12-23 | [db330d071b1b](https://github.com/TalonSQU/TESSERA/blob/db330d071b1be6a2cb9cf2090db99cceedfa9753/VERSION) |
| [YAPLIX](https://github.com/TalonSQU/YAPLIX) | 0.0.1 | [v0.0.1](https://github.com/TalonSQU/YAPLIX/releases/tag/v0.0.1) · 2026-10-29 | [77281b158bbf](https://github.com/TalonSQU/YAPLIX/blob/77281b158bbf4ae24098f5f9d24394425bb4521d/package.json) |
| [tinvest-devkit](https://github.com/TalonSQU/tinvest-devkit) | 0.2.19 | [v0.2.0](https://github.com/TalonSQU/tinvest-devkit/releases/tag/v0.2.0) · 2026-12-18 | [ad3ee6e1a9f4](https://github.com/TalonSQU/tinvest-devkit/blob/ad3ee6e1a9f4ee07ff1021aa6eb89199f8a22b11/pyproject.toml) |
| [21%](https://github.com/TalonSQU/21percent) | 0.2.45 | [v0.2.0](https://github.com/TalonSQU/21percent/releases/tag/v0.2.0) · 2026-12-13 | [960a0f10a8aa](https://github.com/TalonSQU/21percent/blob/960a0f10a8aa7e037b54de54baa04aad28d2426f/VERSION) |

<!-- project-status:end -->

---

[К началу портфолио](#инженерное-портфолио)

*В портфолио представлены только публичные проекты. Подробности реализации, актуальный статус и сведения об авторстве находятся в соответствующих репозиториях.*
