import html
import logging
import os
import time
from typing import Any

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatMemberStatus, ParseMode
from telegram.error import Forbidden, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    ChatJoinRequestHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

# ================= CONFIGURATION =================
# It is recommended to pass the token via the BOT_TOKEN environment variable
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN")

# Target channel ID (starts with -100...)
CHANNEL_ID = int(os.getenv("CHANNEL_ID", "-1009999999999"))

# Request lifetime in seconds (expired requests are purged from memory)
REQUEST_TTL_SECONDS = 3600  # 1 hour

# List of sponsor/advertising channels to check subscription for.
# IMPORTANT: The bot MUST be added as an administrator to every channel in this list!
ADS_CHANNELS: list[dict[str, str]] = [
    # {"name": "Channel 1", "username": "@channel1"},
    # {"name": "Channel 2", "username": "@channel2"},
]
# =================================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
# Reduce noisy HTTP logs from httpx
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


def get_pending_users(context: ContextTypes.DEFAULT_TYPE) -> dict[int, dict[str, Any]]:
    """Return the active join requests dictionary stored in bot_data."""
    return context.bot_data.setdefault("pending_users", {})


def cleanup_expired_requests(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Remove expired join requests from memory to prevent memory leaks."""
    pending = get_pending_users(context)
    now = time.time()
    expired_ids = [
        uid
        for uid, data in pending.items()
        if now - data.get("created_at", 0) > REQUEST_TTL_SECONDS
    ]
    for uid in expired_ids:
        pending.pop(uid, None)


def build_verification_keyboard() -> InlineKeyboardMarkup:
    """Build the inline keyboard for the initial human verification step."""
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("✅ Я не бот", callback_data="verify_human")],
            [InlineKeyboardButton("❌ Отмена", callback_data="cancel")],
        ]
    )


def build_subscription_keyboard(is_retry: bool = False) -> InlineKeyboardMarkup:
    """Build the inline keyboard with sponsor channel links and check button."""
    keyboard: list[list[InlineKeyboardButton]] = []
    for channel in ADS_CHANNELS:
        username = channel["username"].lstrip("@")
        keyboard.append(
            [
                InlineKeyboardButton(
                    f"📢 Подписаться на {channel['name']}",
                    url=f"https://t.me/{username}",
                )
            ]
        )

    check_text = "🔄 Проверить снова" if is_retry else "✅ Проверить подписку"
    keyboard.append([InlineKeyboardButton(check_text, callback_data="check_subs")])
    keyboard.append([InlineKeyboardButton("❌ Отмена", callback_data="cancel")])
    return InlineKeyboardMarkup(keyboard)


async def approve_user_request(
    context: ContextTypes.DEFAULT_TYPE, user_id: int, chat_id: int
) -> bool:
    """Approve the user's join request for the target channel."""
    try:
        await context.bot.approve_chat_join_request(chat_id=chat_id, user_id=user_id)
        logger.info("Join request approved for user %s in chat %s", user_id, chat_id)
        return True
    except TelegramError as e:
        logger.error("Failed to approve join request for user %s: %s", user_id, e)
        return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the /start command and resume pending verification if available."""
    if not update.message or not update.effective_user:
        return

    cleanup_expired_requests(context)
    user_id = update.effective_user.id
    pending = get_pending_users(context)

    # If the user already submitted a join request and then pressed /start, trigger verification immediately
    if user_id in pending:
        chat_title = html.escape(pending[user_id].get("chat_title", "канал"))
        await update.message.reply_text(
            f"👋 Для вступления в <b>{chat_title}</b> подтвердите, что вы не бот:",
            reply_markup=build_verification_keyboard(),
            parse_mode=ParseMode.HTML,
        )
        return

    await update.message.reply_text(
        "👋 Привет! Я бот для проверки заявок на вступление в канал.\n"
        "Подайте заявку по пригласительной ссылке, и я сразу отправлю вам проверку здесь.",
        parse_mode=ParseMode.HTML,
    )


async def handle_chat_join_request(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle incoming chat join requests."""
    join_request = update.chat_join_request
    if not join_request:
        return

    chat = join_request.chat
    user = join_request.from_user

    # Ignore join requests from channels other than CHANNEL_ID
    if chat.id != CHANNEL_ID:
        logger.warning(
            "Received join request from unexpected channel %s (%s), expected %s",
            chat.title,
            chat.id,
            CHANNEL_ID,
        )
        return

    cleanup_expired_requests(context)
    pending = get_pending_users(context)

    logger.info(
        "Join request received from %s (ID: %s) for channel %s",
        user.full_name,
        user.id,
        chat.title,
    )

    pending[user.id] = {
        "chat_id": chat.id,
        "chat_title": chat.title or "КАНАЛ",
        "username": user.username,
        "full_name": user.full_name,
        "step": "verification",
        "created_at": time.time(),
    }

    safe_title = html.escape(chat.title or "КАНАЛ")

    try:
        # Telegram allows bots to initiate a DM within ~5 minutes of a join request
        await context.bot.send_message(
            chat_id=user.id,
            text=f"👋 Для вступления в <b>{safe_title}</b>, пожалуйста, подтвердите, что вы не бот:",
            reply_markup=build_verification_keyboard(),
            parse_mode=ParseMode.HTML,
        )
        logger.info("Verification prompt sent to user %s", user.id)

    except Forbidden:
        # User blocked the bot or restricted DMs; keep the request pending so they can trigger it via /start
        logger.warning(
            "Cannot message user %s (bot blocked or DMs restricted). Keeping request pending for /start.",
            user.id,
        )
    except TelegramError as e:
        logger.error("Error sending verification message to user %s: %s", user.id, e)


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle inline keyboard button presses."""
    query = update.callback_query
    if not query or not query.from_user:
        return

    await query.answer()
    cleanup_expired_requests(context)

    user_id = query.from_user.id
    pending = get_pending_users(context)

    if user_id not in pending:
        await query.edit_message_text(
            "❌ Заявка устарела или не найдена. Пожалуйста, подайте заявку в канал повторно."
        )
        return

    user_data = pending[user_id]
    chat_id = user_data["chat_id"]

    if query.data == "verify_human":
        # If no sponsor channels are configured, approve immediately after human check
        if not ADS_CHANNELS:
            if await approve_user_request(context, user_id, chat_id):
                await query.edit_message_text(
                    "✅ <b>Проверка пройдена!</b> Добро пожаловать в канал!",
                    parse_mode=ParseMode.HTML,
                )
                pending.pop(user_id, None)
            else:
                await query.edit_message_text(
                    "❌ Не удалось одобрить заявку. Возможно, она уже была обработана."
                )
            return

        user_data["step"] = "check_subscription"
        await query.edit_message_text(
            "📢 Для завершения проверки подпишитесь на каналы ниже:\n\n"
            "После подписки нажмите кнопку <b>«Проверить подписку»</b>.",
            reply_markup=build_subscription_keyboard(is_retry=False),
            parse_mode=ParseMode.HTML,
        )

    elif query.data == "check_subs":
        not_subscribed: list[str] = []

        for channel in ADS_CHANNELS:
            try:
                member = await context.bot.get_chat_member(
                    chat_id=channel["username"],
                    user_id=user_id,
                )
                if member.status in (ChatMemberStatus.LEFT, ChatMemberStatus.BANNED):
                    not_subscribed.append(channel["name"])
            except TelegramError as e:
                logger.error(
                    "Subscription check failed for %s (user %s): %s",
                    channel["username"],
                    user_id,
                    e,
                )
                not_subscribed.append(channel["name"])

        if not not_subscribed:
            if await approve_user_request(context, user_id, chat_id):
                await query.edit_message_text(
                    "✅ <b>Проверка пройдена!</b> Добро пожаловать в канал!",
                    parse_mode=ParseMode.HTML,
                )
                pending.pop(user_id, None)
            else:
                await query.edit_message_text(
                    "❌ Произошла ошибка при добавлении в канал. Попробуйте подать заявку снова."
                )
        else:
            missing_list = "\n".join(
                f"• <b>{html.escape(name)}</b>" for name in not_subscribed
            )
            new_text = (
                f"❌ Вы не подписаны на ({len(not_subscribed)}):\n"
                f"{missing_list}\n\n"
                "Подпишитесь на все каналы и нажмите <b>«Проверить снова»</b>."
            )
            # Prevent "Message is not modified" BadRequest if the user clicks retry without subscribing
            try:
                await query.edit_message_text(
                    new_text,
                    reply_markup=build_subscription_keyboard(is_retry=True),
                    parse_mode=ParseMode.HTML,
                )
            except TelegramError:
                pass

    elif query.data == "cancel":
        try:
            await context.bot.decline_chat_join_request(
                chat_id=chat_id,
                user_id=user_id,
            )
            await query.edit_message_text(
                "❌ <b>Заявка отклонена.</b>",
                parse_mode=ParseMode.HTML,
            )
        except TelegramError as e:
            logger.error("Failed to decline join request for user %s: %s", user_id, e)
            await query.edit_message_text("❌ Заявка отменена.")
        finally:
            pending.pop(user_id, None)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle plain text messages in private chats."""
    if not update.message or not update.effective_user:
        return

    cleanup_expired_requests(context)
    user_id = update.effective_user.id
    pending = get_pending_users(context)

    if user_id in pending:
        await update.message.reply_text(
            "👆 Пожалуйста, используйте <b>кнопки</b> под сообщением выше для прохождения проверки.",
            parse_mode=ParseMode.HTML,
        )
    else:
        await update.message.reply_text(
            "Отправьте заявку на вступление в канал, и я свяжусь с вами здесь."
        )


def main() -> None:
    """Initialize and start the Telegram bot."""
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_BOT_TOKEN":
        raise ValueError("BOT_TOKEN is not set! Configure BOT_TOKEN in code or environment variables.")

    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button_callback))
    application.add_handler(
        MessageHandler(filters.ChatType.PRIVATE & filters.TEXT & ~filters.COMMAND, handle_message)
    )
    application.add_handler(ChatJoinRequestHandler(handle_chat_join_request))

    logger.info("Bot is running. Waiting for join requests for channel ID: %s", CHANNEL_ID)
    logger.info("Ensure the bot is an administrator in the target channel and all ADS_CHANNELS!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()