**Русский** · [English](README.en.md)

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

[Персональный сайт](https://talonsqu.github.io/TalonSQU/) · [Полное инженерное портфолио →](PORTFOLIO.md) · [Активность](ACTIVITY.md) · [Решения и результаты](CASES.md) · [Экосистема](ECOSYSTEM.md) · [Демонстрации](SHOWCASE.md)

**[Актуальное состояние проектов](PROJECT-STATUS.md)** · [Релизы GitHub](ACTIVITY.md)

**Навигация:** [Ключевые проекты](#01--ключевые-проекты) · [Другие проекты](#02--другие-публичные-проекты) · [Компетенции](#03--инженерные-компетенции) · [Инженерный подход](#04--инженерные-принципы) · [Статистика](#05--публичное-портфолио-в-цифрах)

---

## 01 / Ключевые проекты

### TESSERA — инфраструктура AI-агентов

<a href="https://github.com/TalonSQU/TESSERA"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/tessera-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/tessera-light.svg"><img src="assets/projects/tessera-dark.svg" alt="Репозиторий TESSERA" width="440"></picture></a>

Независимые Agent Skills для аудита, микроверсионирования, Git/CI, очистки и функциональной приёмки ([FlowParity](https://github.com/TalonSQU/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/skills/flow-parity/SKILL.md)).

**Исторический результат:** первый неизменяемый публичный релиз `v0.1.1`, четыре навыка и архив каталога. Историческая приёмка TD17 в Windows Codex CLI; автоматическая активация не подтверждена.

[Релиз v0.1.1](https://github.com/TalonSQU/TESSERA/releases/tag/v0.1.1) · [Приёмка](https://github.com/TalonSQU/TESSERA/blob/main/docs/AGENT_PILOT.md) · [Доказательства сборки](https://github.com/TalonSQU/TESSERA/blob/main/docs/TRUSTED_BUILD.md)

`Python · Agent Skills · GitHub Actions`

### 21% — образовательная платформа финансового клуба

<a href="https://github.com/TalonSQU/21percent"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/21percent-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/21percent-light.svg"><img src="assets/projects/21percent-dark.svg" alt="Репозиторий 21%" width="440"></picture></a>

SIGNAL ROOM и MAXIMUS: адаптивный портал, лента клуба, лекции, учебные инструменты и облачный Telegram-бот.

**Результат:** опубликован `v0.2.0` 13 декабря 2026 года; навигация через Mini App и первый облачный выпуск на Cloudflare Worker. ARENA и ZION не входили в этот выпуск; реальные сделки и универсальная доступность не заявлены.

[Релиз v0.2.0](https://github.com/TalonSQU/21percent/releases/tag/v0.2.0) · [Демонстрация](SHOWCASE.md)

`GitHub Pages · Cloudflare Workers · Telegram Bot API · Mini App`

### YAPLIX — генерация игр с ИИ

<a href="https://github.com/TalonSQU/YAPLIX"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/yaplix-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/yaplix-light.svg"><img src="assets/projects/yaplix-dark.svg" alt="Репозиторий YAPLIX" width="440"></picture></a>

Командный проект «ИТ-спринт 2026». Основной разработчик и интегратор: генерация HTML5-игр, серверная часть, хранение версий и автономный экспорт.

**Результат:** документирована реальная генерация через Ollama Cloud на Ubuntu Lite; отдельный тест подтвердил сохранение версии в SQLite и точный HTML-экспорт. Все модели и устройства не проверены.

[Проверки кандидата](https://github.com/TalonSQU/YAPLIX/blob/main/docs/submission-verification.md) · [Авторство](https://github.com/TalonSQU/YAPLIX/blob/main/AUTHORS.md)

`TypeScript · Node.js · SQLite · Playwright`

---

## 02 / Другие публичные проекты

- [tinvest-devkit](https://github.com/TalonSQU/tinvest-devkit) — инструментарий T-Invest API в режиме чтения: точная арифметика, проверка области счёта и CLI.
- ScopeAnchor — [компонент контракта задачи TESSERA](https://github.com/TalonSQU/TESSERA/blob/1e0c2f5b2f8be987b98b044127e22d3939e3930c/skills/repository-workflow/references/TASK_CONTRACT.md), а не отдельный проект.

## 03 / Инженерные компетенции

**AI Engineering:** агентные навыки, управляемые LLM-процессы и автоматизация.

**Backend:** Python, TypeScript, REST API, SQL, SQLite и финансовые интеграции.

**Engineering Quality:** Git, CI/CD, тестирование, безопасность и воспроизводимые сборки.

## 04 / Инженерные принципы

Algorithm First: детерминированные инструменты для повторяемых операций, ИИ для исследования и сложных задач. Чёткие критерии, небольшие проверяемые шаги, минимальные полномочия и доказательная приёмка. Подробный процесс и карта компетенций — в полной версии.

## 05 / Публичное портфолио в цифрах

В витрине четыре публичных проекта. Снимок основных языков и дат push автоматически проверяется через GitHub Actions; это метаданные репозиториев, не оценка навыков.

[Подробные проекты, доказательства, схема разработки и статистика →](PORTFOLIO.md)

[К началу портфолио](#инженерное-портфолио)
