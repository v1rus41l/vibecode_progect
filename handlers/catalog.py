from telegram import Update
from telegram.ext import ContextTypes
from database import get_categories, get_products_by_category
from keyboards import categories_keyboard, products_keyboard, main_menu_keyboard
from states import BROWSING_CATEGORIES, BROWSING_PRODUCTS


async def show_categories(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    categories = await get_categories()
    await query.edit_message_text("📦 Выберите категорию:", reply_markup=categories_keyboard(categories))
    return BROWSING_CATEGORIES


async def select_category(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    category_id = int(query.data.split(":")[1])
    context.user_data["current_category"] = category_id
    products = await get_products_by_category(category_id)
    await query.edit_message_text("🛍 Выберите товар:", reply_markup=products_keyboard(products, category_id))
    return BROWSING_PRODUCTS


async def back_to_products(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    category_id = int(query.data.split(":")[2])
    context.user_data["current_category"] = category_id
    products = await get_products_by_category(category_id)
    await query.edit_message_text("🛍 Выберите товар:", reply_markup=products_keyboard(products, category_id))
    return BROWSING_PRODUCTS


async def back_to_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "👋 Добро пожаловать в <b>Vape Shop</b>!\n\nВыберите действие:",
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML",
    )
    return BROWSING_CATEGORIES
