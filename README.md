**Русский** · [English](README.en.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/talonsqu-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/talonsqu-light.svg">
  <img src="assets/talonsqu-dark.svg" alt="TalonSQU — фирменный знак профиля" width="100%">
</picture>

# Инженерное портфолио

**Разработчик ПО · AI Engineering · Backend · Automation**

Разрабатываю инструменты для управляемой работы AI-агентов, серверные приложения и API-интеграции. Мой фокус — автоматизация с явными критериями приёмки, тестами и воспроизводимой поставкой.

[Персональный сайт](https://talonsqu.github.io/TalonSQU/) · [Полное инженерное портфолио →](PORTFOLIO.md) · [Активность](ACTIVITY.md) · [Кейсы](CASES.md) · [Экосистема](ECOSYSTEM.md) · [Демонстрации](SHOWCASE.md)

**Навигация:** [Ключевые проекты](#01--ключевые-проекты) · [Другие проекты](#02--другие-публичные-проекты) · [Компетенции](#03--инженерные-компетенции) · [Инженерный подход](#04--инженерные-принципы) · [Статистика](#05--публичное-портфолио-в-цифрах)

---

## 01 / Ключевые проекты

### TESSERA — инфраструктура AI-агентов

<a href="https://github.com/TalonSQU/TESSERA"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/tessera-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/tessera-light.svg"><img src="assets/projects/tessera-dark.svg" alt="Репозиторий TESSERA" width="440"></picture></a>

Независимые Agent Skills для аудита, микроверсионирования, Git/CI и безопасной очистки проектов.

**Результат:** принят сценарий TD17 в Windows Codex CLI; для `v0.0.21` подтверждены сборка, GitHub attestation и независимая проверка SHA-256. Полная автоматическая активация навыков не подтверждена.

[Приёмка](https://github.com/TalonSQU/TESSERA/blob/main/docs/AGENT_PILOT.md) · [Доказательства сборки](https://github.com/TalonSQU/TESSERA/blob/main/docs/TRUSTED_BUILD.md)

`Python · Agent Skills · GitHub Actions`

### YAPLIX — генерация игр с ИИ

<a href="https://github.com/TalonSQU/YAPLIX"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/yaplix-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/yaplix-light.svg"><img src="assets/projects/yaplix-dark.svg" alt="Репозиторий YAPLIX" width="440"></picture></a>

Командный проект «ИТ-спринт 2026». Основной разработчик и интегратор: генерация HTML5-игр, серверная часть, хранение версий и автономный экспорт.

**Результат:** документирована реальная генерация через Ollama Cloud на Ubuntu Lite; отдельный тест подтвердил сохранение версии в SQLite и точный HTML-экспорт. Все модели и устройства не проверены.

[Проверки кандидата](https://github.com/TalonSQU/YAPLIX/blob/main/docs/submission-verification.md) · [Авторство](https://github.com/TalonSQU/YAPLIX/blob/main/AUTHORS.md)

`TypeScript · Node.js · SQLite · Playwright`

### tinvest-devkit — финансовые API

<a href="https://github.com/TalonSQU/tinvest-devkit"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/projects/tinvest-devkit-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/projects/tinvest-devkit-light.svg"><img src="assets/projects/tinvest-devkit-dark.svg" alt="Репозиторий tinvest-devkit" width="440"></picture></a>

Python-инструментарий T-Invest API в режиме чтения: точная арифметика, проверка области счёта, ограниченная пагинация и CLI.

**Результат:** CI коммита `61ceddf` подтвердил модульные тесты и сборку wheel на Windows и Ubuntu (Python 3.11), без проверки реального брокерского счёта.

[Границы безопасности](https://github.com/TalonSQU/tinvest-devkit/blob/main/docs/SECURITY.md) · [CI](https://github.com/TalonSQU/tinvest-devkit/actions/runs/41541475722)

`Python · T-Invest SDK · Decimal · pytest`

---

## 02 / Другие публичные проекты

- [ScopeAnchor](https://github.com/TalonSQU/ScopeAnchor) — формализация целей, границ и критериев приёмки для Codex.
- [FlowParity](https://github.com/TalonSQU/FlowParity) — функциональный анализ и доказательная UX-приёмка; структурная проверка не заменяет тестирование приложения.
- [21%](https://github.com/TalonSQU/21percent) — образовательная платформа финансового клуба Школы 21: SIGNAL ROOM и облачный Telegram-бот MAXIMUS ([v0.2.0](https://github.com/TalonSQU/21percent/releases/tag/v0.2.0)).

## 03 / Инженерные компетенции

**AI Engineering:** агентные навыки, управляемые LLM-процессы и автоматизация.

**Backend:** Python, TypeScript, REST API, SQL, SQLite и финансовые интеграции.

**Engineering Quality:** Git, CI/CD, тестирование, безопасность и воспроизводимые сборки.

## 04 / Инженерные принципы

Algorithm First: детерминированные инструменты для повторяемых операций, ИИ для исследования и сложных задач. Чёткие критерии, небольшие проверяемые шаги, минимальные полномочия и доказательная приёмка. Подробный процесс и карта компетенций — в полной версии.

## 05 / Публичное портфолио в цифрах

В витрине шесть публичных проектов. Снимок основных языков и дат push автоматически проверяется через GitHub Actions; это метаданные репозиториев, не оценка навыков.

[Подробные проекты, доказательства, схема разработки и статистика →](PORTFOLIO.md)

[К началу портфолио](#инженерное-портфолио)
