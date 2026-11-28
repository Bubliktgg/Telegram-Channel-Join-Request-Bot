# Telegram Channel Join Request Bot

A Telegram bot built with `python-telegram-bot` (v20+) that automates channel join requests with human verification, sponsor channel subscription checks, automatic request expiration (TTL), and safe HTML formatting.

## Features
- 🤖 **Target Channel Filtering:** Processes join requests strictly for the configured `CHANNEL_ID`.
- ✅ **Human Verification:** Interactive inline button ("I'm not a bot") before granting access.
- 📢 **Sponsor Subscription Check:** Verifies user membership across multiple sponsor channels (`ADS_CHANNELS`), or approves immediately if the list is empty.
- 🔄 **Retry & DM Fallback:** Handles cases where DMs are restricted (resumes verification via `/start`) and prevents `Message is not modified` errors on repeated checks.
- ⏳ **Automatic Expiration (TTL):** Purges stale pending requests from memory after `REQUEST_TTL_SECONDS` (default: 1 hour).
- 🛡️ **Safe HTML Escaping:** Escapes channel titles and dynamic strings using `html.escape()` to prevent formatting errors.

## Requirements
- Python 3.9+
- `python-telegram-bot` v20.0+

## Installation

1. **Clone the repository**
```bash
git clone https://github.com/jerseydrush/Telegram-Channel-Join-Request-Bot/
cd Telegram-Channel-Join-Request-Bot

```

2. **Install dependencies**

```bash
pip install "python-telegram-bot>=20.0"

```

## Quick Start

1. **Create a bot** via [@BotFather](https://t.me/botfather) and copy the API token.
2. **Add the bot to your target channel** as an administrator with the **"Invite Users via Link" / "Approve Join Requests"** permission enabled.
3. **Add the bot to all sponsor channels** (`ADS_CHANNELS`) as an administrator so it can verify member subscriptions via `getChatMember`.
4. **Configure** `BOT_TOKEN`, `CHANNEL_ID`, and `ADS_CHANNELS` in `bot.py` (or pass `BOT_TOKEN` and `CHANNEL_ID` as environment variables).
5. **Run the bot**:

```bash
python bot.py

```

## Configuration

```python
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN")
CHANNEL_ID = int(os.getenv("CHANNEL_ID", "-1009999999999"))
REQUEST_TTL_SECONDS = 3600  # 1 hour

ADS_CHANNELS: list[dict[str, str]] = [
    {"name": "Channel 1", "username": "@channel1"},
    {"name": "Channel 2", "username": "@channel2"},
]

```

---

# Telegram бот для заявок в канал

Telegram-бот на базе `python-telegram-bot` (v20+) для автоматической обработки заявок на вступление в канал с капчей «Я не бот», проверкой подписки на спонсорские каналы, автоочисткой устаревших заявок (TTL) и безопасным HTML-форматированием.

## Возможности

* 🤖 **Фильтрация по каналу:** обрабатывает заявки только для указанного `CHANNEL_ID` и игнорирует посторонние каналы.


* ✅ **Проверка на бота:** интерактивная кнопка подтверждения («Я не бот») перед одобрением заявки.


* 📢 **Проверка спонсорских подписок:** проверяет подписку на все каналы из `ADS_CHANNELS` (если список пуст — одобряет заявку сразу после капчи).


* 🔄 **Восстановление через `/start` и защита от спама:** если ЛС пользователя недоступны, заявка остаётся в ожидании и запускается при нажатии `/start`; повторные клики по проверке не вызывают ошибок Telegram API.


* ⏳ **Автоочистка памяти (TTL):** удаляет просроченные заявки по истечении `REQUEST_TTL_SECONDS` (по умолчанию 1 час).


* 🛡️ **Безопасный HTML:** экранирует названия каналов через `html.escape()`, защищая разметку от спецсимволов.



## Требования

* Python 3.9+
* `python-telegram-bot` v20.0+

## Установка

1. **Клонируйте репозиторий**

```bash
git clone https://github.com/jerseydrush/Telegram-Channel-Join-Request-Bot/
cd Telegram-Channel-Join-Request-Bot

```

2. **Установите зависимости**

```bash
pip install "python-telegram-bot>=20.0"

```

## Быстрый старт

1. **Создайте бота** через [@BotFather](https://t.me/botfather) и получите токен.
2. **Добавьте бота в целевой канал** как администратора с правом **принимать заявки на вступление**.
3. **Добавьте бота во все спонсорские каналы** (`ADS_CHANNELS`) как администратора — это необходимо для проверки статуса подписки участников через `getChatMember`.


4. **Настройте** `BOT_TOKEN`, `CHANNEL_ID` и `ADS_CHANNELS` в `bot.py` (либо задайте `BOT_TOKEN` и `CHANNEL_ID` через переменные окружения).


5. **Запустите бота**:

```bash
python bot.py

```

## Настройка

```python
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN")
CHANNEL_ID = int(os.getenv("CHANNEL_ID", "-1009999999999"))
REQUEST_TTL_SECONDS = 3600  # 1 час

ADS_CHANNELS: list[dict[str, str]] = [
    {"name": "Канал 1", "username": "@channel1"},
    {"name": "Канал 2", "username": "@channel2"},
]

```