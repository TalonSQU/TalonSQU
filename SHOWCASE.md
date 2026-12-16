# Демонстрации проектов

**Русский** · [English](SHOWCASE.en.md)

[Краткое портфолио](README.md) · [Полное портфолио](PORTFOLIO.md) · [Активность](ACTIVITY.md) · [Кейсы](CASES.md) · [Экосистема](ECOSYSTEM.md)

Фактические интерфейсы, примеры использования и первичные доказательства работы четырёх публичных проектов. Скриншоты YAPLIX взяты из опубликованного исходного репозитория и закреплены за конкретным коммитом. Примеры CLI и навыков — не имитация успешного запуска.

## YAPLIX — от идеи до браузерной игры

**1. Формулировка идеи и выбор модели.**

<img src="https://raw.githubusercontent.com/TalonSQU/YAPLIX/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/docs/images/create-desktop.png" alt="YAPLIX: поле идеи игры и выбранная модель Ollama Cloud; до генерации" width="800">

**2. Запущенная игра «Лови звёзды».**

<img src="https://raw.githubusercontent.com/TalonSQU/YAPLIX/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/docs/images/gameplay-desktop.png" alt="YAPLIX: сгенерированная игра с управляемой корзиной, счётом и паузой" width="800">

**3. Библиотека сохранённых игр на узком экране.**

<img src="https://raw.githubusercontent.com/TalonSQU/YAPLIX/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/docs/images/library-mobile-390.png" alt="YAPLIX: библиотека сохранённых игр и нижняя навигация в viewport 390 на 844" width="390">

Согласно первичному README, снимки получены в Ubuntu Lite v0.0.1 в изолированном браузерном профиле, игра создана реальным запросом к Ollama Cloud, запуск и управление клавиатурой проверены. Мобильный кадр — viewport 390 × 844, не физический телефон. Статус технической проверки не означает, что механика, победа или поражение подтверждены.

[Оригинал демонстрации и инструкции](https://github.com/TalonSQU/YAPLIX/blob/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/README.md) · [Авторство](https://github.com/TalonSQU/YAPLIX/blob/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/AUTHORS.md) · [Релизы](https://github.com/TalonSQU/YAPLIX/releases)

## 21% — опубликованный образовательный портал

[Открыть портал финансового клуба](https://talonsqu.github.io/21percent/)

В опубликованном выпуске v0.2.0 (13 декабря 2026 года) SIGNAL ROOM и MAXIMUS объединяют адаптивный портал, ленту клуба, лекции, семь инструментов MATRIX, учебный OASIS и облачный Telegram-бот с переходами в Mini App. Бот: @MaximusMD_bot. Согласно заметкам выпуска, штатный webhook не требует работающего компьютера организатора. Это описание опубликованного объёма, а не самостоятельный тест бота.

**Границы:** первый облачный выпуск; ARENA и ZION в планах. Реальные сделки, рейтинги, закрытый доступ, приём средств, полностью проверенный откат после подключения webhook, отдельная живая приёмка форм и универсальная доступность из РФ без VPN не заявлены завершёнными.

[Релиз v0.2.0](https://github.com/TalonSQU/21percent/releases/tag/v0.2.0) · [Сценарий приёмки v0.2.0](https://github.com/TalonSQU/21percent/blob/f7ae11f0a916d169c7cacb85ae5fd2d8d8dcdfe7/docs/RELEASE_020_ACCEPTANCE.md)

Исторические источники v0.1.0: 

[Контроль готовности 0.1.0](https://github.com/TalonSQU/21percent/blob/182766ffb346aeffff685908f0f3b3fa1dbea5a7/docs/RELEASE_010.md) · [Описание экосистемы](https://github.com/TalonSQU/21percent/blob/182766ffb346aeffff685908f0f3b3fa1dbea5a7/docs/ECOSYSTEM.md) · [Релиз v0.1.0](https://github.com/TalonSQU/21percent/releases/tag/v0.1.0)

## TESSERA — каталог и доверенная сборка

Вместо вымышленного интерфейса — машиночитаемый каталог четырёх независимых навыков с отдельными версиями и точными refs: Microversion Release, Project Audit, Project Cleanup и Repository Workflow.

Первый неизменяемый публичный релиз v0.1.1 (9 декабря 2026 года) содержит эти четыре навыка и доступный для загрузки архив каталога. [Релиз v0.1.1](https://github.com/TalonSQU/TESSERA/releases/tag/v0.1.1) · [Каталог выпуска на точном коммите](https://github.com/TalonSQU/TESSERA/blob/99128263d2b3d1202be6be5b4a93c49d02ea23ca/CATALOG.json). Ссылки ниже — исторические доказательства, а не текущий выпуск.

[Открыть CATALOG.json](https://github.com/TalonSQU/TESSERA/blob/6ca0673fe7929b58ee33fdb2b2502db8169edf66/CATALOG.json) · [Документированный процесс и ограничения](https://github.com/TalonSQU/TESSERA/blob/6ca0673fe7929b58ee33fdb2b2502db8169edf66/docs/AGENT_PILOT.md) · [Историческая проверка подписывающей сборки v0.0.21](https://github.com/TalonSQU/TESSERA/actions/runs/45348928593)

Каталог описывает содержимое, не подтверждает автоматическую активацию; успешная сборка конкретного тега не заменяет продуктовый релиз.

## tinvest-devkit — чтение счетов

Опубликованный Python-пример создаёт read-only клиент из настроек, вызывает `get_accounts()` и выводит идентификатор, имя и статус каждого счёта. В профиле не публикуются реальные ответы API, токены или персональные финансовые данные.

[Пример accounts.py](https://github.com/TalonSQU/tinvest-devkit/blob/61ceddfcadca58aa9cd246694efac42b4b000ee7/examples/accounts.py) · [Границы безопасности](https://github.com/TalonSQU/tinvest-devkit/blob/61ceddfcadca58aa9cd246694efac42b4b000ee7/docs/SECURITY.md) · [CI на Windows и Ubuntu](https://github.com/TalonSQU/tinvest-devkit/actions/runs/41541475722)

Это демонстрация исходного кода; CI не доказывает проверку реального брокерского счёта.

## TESSERA / ScopeAnchor — формализация задания

Пример исправления ошибки экспорта превращает запрос в контракт: цель, область, исключения, инварианты, критерии, тесты, условия остановки и отчёт.

[Готовый пример задания](https://github.com/TalonSQU/TESSERA/blob/1e0c2f5b2f8be987b98b044127e22d3939e3930c/skills/repository-workflow/examples/complete-task.md)

Пример показывает структуру контракта, а не фактическое выполнение ремонта или автоматический вызов навыка.

## TESSERA / FlowParity — проверяемый пользовательский сценарий

Синтетический CSV-пример демонстрирует описание сценария и связь с проверками: заголовок и одна строка с Unicode-текстом.

[Описание синтетической fixture](https://github.com/TalonSQU/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/skills/flow-parity/tests/demo-spec.md) · [Машиночитаемый пример](https://github.com/TalonSQU/TESSERA/blob/fc7599590bfeafd336effa23cbf52cabb6c4baee/skills/flow-parity/tests/demo.json)

Это локальный демонстрационный пример схемы, не внешний продукт и не доказательство реального тестирования другого приложения.

[Краткое портфолио](README.md)
