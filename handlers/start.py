from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from keyboards import main_menu_keyboard
from states import BROWSING_CATEGORIES

WELCOME = (
    "👋 Добро пожаловать в <b>Vape Shop</b>!\n\n"
    "Выберите действие:"
)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text(WELCOME, reply_markup=main_menu_keyboard(), parse_mode="HTML")
    return BROWSING_CATEGORIES
