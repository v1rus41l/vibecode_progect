from __future__ import annotations
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from database import (
    get_categories, get_products_by_category, get_product,
    add_product, add_category, update_product_field, delete_product,
    rename_category, delete_category, count_products_in_category,
)
from config import ADMIN_CHAT_ID
from states import (
    ADMIN_MENU,
    ADMIN_ADD_CAT, ADMIN_ADD_CAT_NEW, ADMIN_ADD_NAME, ADMIN_ADD_DESC,
    ADMIN_ADD_PRICE, ADMIN_ADD_STOCK,
    ADMIN_EDIT_CAT, ADMIN_EDIT_PROD, ADMIN_EDIT_FIELD, ADMIN_EDIT_VAL,
    ADMIN_DEL_CAT, ADMIN_DEL_PROD, ADMIN_DEL_CONFIRM,
    ADMIN_CAT_MENU, ADMIN_CAT_ADD_NAME,
    ADMIN_CAT_RENAME_SELECT, ADMIN_CAT_RENAME_ENTER,
    ADMIN_CAT_DEL_SELECT, ADMIN_CAT_DEL_CONFIRM,
)

FIELD_LABELS = {
    "name": "Название",
    "description": "Описание",
    "price": "Цена",
    "stock": "Количество в наличии",
}

_ADMIN_MENU_TEXT = "🛠 <b>Панель администратора</b>\n\nВыберите действие:"

_ADMIN_MENU_KB = InlineKeyboardMarkup([
    [InlineKeyboardButton("➕ Добавить товар",      callback_data="adm:add_prod")],
    [InlineKeyboardButton("✏️ Редактировать товар", callback_data="adm:edit_prod")],
    [InlineKeyboardButton("🗑 Удалить товар",       callback_data="adm:del_prod")],
    [InlineKeyboardButton("📂 Категории",           callback_data="adm:cats")],
    [InlineKeyboardButton("❌ Закрыть",             callback_data="adm:close")],
])

_CAT_MENU_KB = InlineKeyboardMarkup([
    [InlineKeyboardButton("➕ Добавить категорию",    callback_data="adm:cat_add")],
    [InlineKeyboardButton("✏️ Переименовать категорию", callback_data="adm:cat_rename")],
    [InlineKeyboardButton("🗑 Удалить категорию",    callback_data="adm:cat_del")],
    [InlineKeyboardButton("↩️ Назад",               callback_data="adm:back_menu")],
])


def _is_admin(update: Update) -> bool:
    return update.effective_user.id == ADMIN_CHAT_ID


async def _send_menu(update: Update) -> None:
    if update.callback_query:
        await update.callback_query.edit_message_text(
            _ADMIN_MENU_TEXT, reply_markup=_ADMIN_MENU_KB, parse_mode="HTML"
        )
    else:
        await update.message.reply_text(
            _ADMIN_MENU_TEXT, reply_markup=_ADMIN_MENU_KB, parse_mode="HTML"
        )


async def _categories_kb(prefix: str, back: str = "adm:back_menu") -> InlineKeyboardMarkup:
    categories = await get_categories()
    rows = [[InlineKeyboardButton(c["name"], callback_data=f"{prefix}{c['id']}")] for c in categories]
    rows.append([InlineKeyboardButton("↩️ Назад", callback_data=back)])
    return InlineKeyboardMarkup(rows)


# ── Entry point ──────────────────────────────────────────────────────────────

async def cmd_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not _is_admin(update):
        await update.message.reply_text("⛔ Нет доступа.")
        return ConversationHandler.END
    context.user_data.clear()
    await _send_menu(update)
    return ADMIN_MENU


# ── Main menu routing ────────────────────────────────────────────────────────

async def menu_route(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    action = query.data.split(":")[1]

    if action == "back_menu":
        await _send_menu(update)
        return ADMIN_MENU

    if action == "close":
        await query.edit_message_text("Панель закрыта.")
        return ConversationHandler.END

    if action == "add_prod":
        categories = await get_categories()
        rows = [[InlineKeyboardButton(c["name"], callback_data=f"ap_cat:{c['id']}")] for c in categories]
        rows.append([InlineKeyboardButton("➕ Новая категория", callback_data="ap_cat:new")])
        rows.append([InlineKeyboardButton("↩️ Назад", callback_data="adm:back_menu")])
        await query.edit_message_text(
            "➕ <b>Добавление товара</b>\n\nВыберите категорию:",
            reply_markup=InlineKeyboardMarkup(rows),
            parse_mode="HTML",
        )
        return ADMIN_ADD_CAT

    if action == "edit_prod":
        kb = await _categories_kb("ep_cat:")
        await query.edit_message_text(
            "✏️ <b>Редактирование товара</b>\n\nВыберите категорию:",
            reply_markup=kb, parse_mode="HTML",
        )
        return ADMIN_EDIT_CAT

    if action == "del_prod":
        kb = await _categories_kb("dp_cat:")
        await query.edit_message_text(
            "🗑 <b>Удаление товара</b>\n\nВыберите категорию:",
            reply_markup=kb, parse_mode="HTML",
        )
        return ADMIN_DEL_CAT

    if action == "cats":
        await query.edit_message_text(
            "📂 <b>Управление категориями</b>\n\nВыберите действие:",
            reply_markup=_CAT_MENU_KB, parse_mode="HTML",
        )
        return ADMIN_CAT_MENU

    if action == "cat_add":
        await query.edit_message_text("Введите название новой категории:")
        return ADMIN_CAT_ADD_NAME

    if action == "cat_rename":
        kb = await _categories_kb("ac_rename:", back="adm:cats")
        await query.edit_message_text("Выберите категорию для переименования:", reply_markup=kb)
        return ADMIN_CAT_RENAME_SELECT

    if action == "cat_del":
        kb = await _categories_kb("ac_del:", back="adm:cats")
        await query.edit_message_text("Выберите категорию для удаления:", reply_markup=kb)
        return ADMIN_CAT_DEL_SELECT

    return ADMIN_MENU


# ── Add product ──────────────────────────────────────────────────────────────

async def add_choose_cat(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    data = query.data[len("ap_cat:"):]
    if data == "new":
        await query.edit_message_text("Введите название новой категории:")
        return ADMIN_ADD_CAT_NEW
    context.user_data["np"] = {"category_id": int(data)}
    await query.edit_message_text("Введите название товара:")
    return ADMIN_ADD_NAME


async def add_new_cat_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    name = update.message.text.strip()
    cat_id = await add_category(name)
    context.user_data["np"] = {"category_id": cat_id}
    await update.message.reply_text(f"✅ Категория «{name}» создана.\n\nВведите название товара:")
    return ADMIN_ADD_NAME


async def _guard_np(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Returns False and resets to menu if 'np' session data is missing."""
    if "np" not in context.user_data:
        await update.message.reply_text(
            "⚠️ Сессия прервана. Возвращаюсь в меню.",
            reply_markup=_ADMIN_MENU_KB,
        )
        return False
    return True


async def add_prod_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not await _guard_np(update, context):
        return ADMIN_MENU
    context.user_data["np"]["name"] = update.message.text.strip()
    await update.message.reply_text("Введите описание:")
    return ADMIN_ADD_DESC


async def add_prod_desc(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not await _guard_np(update, context):
        return ADMIN_MENU
    context.user_data["np"]["description"] = update.message.text.strip()
    await update.message.reply_text("Введите цену (например: 9.99):")
    return ADMIN_ADD_PRICE


async def add_prod_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not await _guard_np(update, context):
        return ADMIN_MENU
    try:
        context.user_data["np"]["price"] = float(update.message.text.strip().replace(",", "."))
    except ValueError:
        await update.message.reply_text("Некорректная цена. Введите число:")
        return ADMIN_ADD_PRICE
    await update.message.reply_text("Введите количество в наличии:")
    return ADMIN_ADD_STOCK


async def add_prod_stock(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not await _guard_np(update, context):
        return ADMIN_MENU
    try:
        stock = int(update.message.text.strip())
    except ValueError:
        await update.message.reply_text("Некорректное количество. Введите целое число:")
        return ADMIN_ADD_STOCK
    p = context.user_data.pop("np")
    pid = await add_product(p["category_id"], p["name"], p["description"], p["price"], stock)
    await update.message.reply_text(
        f"✅ <b>Товар добавлен</b> (ID: {pid})\n{p['name']} — {p['price']:.2f}₽, {stock} шт.",
        reply_markup=_ADMIN_MENU_KB, parse_mode="HTML",
    )
    return ADMIN_MENU


# ── Edit product ─────────────────────────────────────────────────────────────

async def edit_choose_cat(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    cat_id = int(query.data[len("ep_cat:"):])
    products = await get_products_by_category(cat_id)
    if not products:
        await query.edit_message_text("В этой категории нет товаров.", reply_markup=_ADMIN_MENU_KB)
        return ADMIN_MENU
    rows = [[InlineKeyboardButton(p["name"], callback_data=f"ep_prod:{p['id']}")] for p in products]
    rows.append([InlineKeyboardButton("↩️ Назад", callback_data="adm:back_menu")])
    await query.edit_message_text("Выберите товар:", reply_markup=InlineKeyboardMarkup(rows))
    return ADMIN_EDIT_PROD


async def edit_choose_prod(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    pid = int(query.data[len("ep_prod:"):])
    p = await get_product(pid)
    context.user_data["ep"] = {"id": pid}
    text = (
        f"📦 <b>{p['name']}</b>\n"
        f"{p['description']}\n"
        f"Цена: {p['price']:.2f}₽ | В наличии: {p['stock']} шт.\n\n"
        "Что изменить?"
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 Название",  callback_data="ep_field:name")],
        [InlineKeyboardButton("📄 Описание",  callback_data="ep_field:description")],
        [InlineKeyboardButton("💰 Цена",      callback_data="ep_field:price")],
        [InlineKeyboardButton("📦 Количество",callback_data="ep_field:stock")],
        [InlineKeyboardButton("↩️ Назад",     callback_data="adm:back_menu")],
    ])
    await query.edit_message_text(text, reply_markup=kb, parse_mode="HTML")
    return ADMIN_EDIT_FIELD


async def edit_choose_field(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    field = query.data[len("ep_field:"):]
    context.user_data["ep"]["field"] = field
    await query.edit_message_text(f"Введите новое значение для «{FIELD_LABELS[field]}»:")
    return ADMIN_EDIT_VAL


async def edit_enter_value(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw = update.message.text.strip()
    ep = context.user_data.pop("ep")
    field = ep["field"]
    if field == "price":
        try:
            value = float(raw.replace(",", "."))
        except ValueError:
            context.user_data["ep"] = ep
            await update.message.reply_text("Некорректная цена:")
            return ADMIN_EDIT_VAL
    elif field == "stock":
        try:
            value = int(raw)
        except ValueError:
            context.user_data["ep"] = ep
            await update.message.reply_text("Некорректное количество:")
            return ADMIN_EDIT_VAL
    else:
        value = raw
    await update_product_field(ep["id"], field, value)
    display = f"{value:.2f}₽" if field == "price" else str(value)
    await update.message.reply_text(
        f"✅ «{FIELD_LABELS[field]}» → <b>{display}</b>",
        reply_markup=_ADMIN_MENU_KB, parse_mode="HTML",
    )
    return ADMIN_MENU


# ── Delete product ───────────────────────────────────────────────────────────

async def del_choose_cat(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    cat_id = int(query.data[len("dp_cat:"):])
    products = await get_products_by_category(cat_id)
    if not products:
        await query.edit_message_text("В этой категории нет товаров.", reply_markup=_ADMIN_MENU_KB)
        return ADMIN_MENU
    rows = [[InlineKeyboardButton(p["name"], callback_data=f"dp_prod:{p['id']}")] for p in products]
    rows.append([InlineKeyboardButton("↩️ Назад", callback_data="adm:back_menu")])
    await query.edit_message_text("Выберите товар для удаления:", reply_markup=InlineKeyboardMarkup(rows))
    return ADMIN_DEL_PROD


async def del_choose_prod(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    pid = int(query.data[len("dp_prod:"):])
    p = await get_product(pid)
    context.user_data["dp_id"] = pid
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Да, удалить", callback_data="dp_confirm")],
        [InlineKeyboardButton("❌ Отмена",      callback_data="adm:back_menu")],
    ])
    await query.edit_message_text(
        f"⚠️ Удалить товар <b>{p['name']}</b> ({p['price']:.2f}₽)?",
        reply_markup=kb, parse_mode="HTML",
    )
    return ADMIN_DEL_CONFIRM


async def del_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    pid = context.user_data.pop("dp_id")
    p = await get_product(pid)
    name = p["name"] if p else f"#{pid}"
    await delete_product(pid)
    await query.edit_message_text(
        f"✅ Товар «{name}» удалён.", reply_markup=_ADMIN_MENU_KB,
    )
    return ADMIN_MENU


# ── Category management ──────────────────────────────────────────────────────

async def cat_add_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    name = update.message.text.strip()
    await add_category(name)
    await update.message.reply_text(
        f"✅ Категория «<b>{name}</b>» добавлена.",
        reply_markup=_CAT_MENU_KB, parse_mode="HTML",
    )
    return ADMIN_CAT_MENU


async def cat_rename_select(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    cat_id = int(query.data[len("ac_rename:"):])
    context.user_data["ac_id"] = cat_id
    await query.edit_message_text("Введите новое название категории:")
    return ADMIN_CAT_RENAME_ENTER


async def cat_rename_enter(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    name = update.message.text.strip()
    cat_id = context.user_data.pop("ac_id")
    await rename_category(cat_id, name)
    await update.message.reply_text(
        f"✅ Категория переименована в «<b>{name}</b>».",
        reply_markup=_CAT_MENU_KB, parse_mode="HTML",
    )
    return ADMIN_CAT_MENU


async def cat_del_select(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    cat_id = int(query.data[len("ac_del:"):])
    context.user_data["ac_id"] = cat_id
    categories = await get_categories()
    cat_name = next(c["name"] for c in categories if c["id"] == cat_id)
    count = await count_products_in_category(cat_id)
    warning = f" и все {count} товаров в ней" if count else ""
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Да, удалить", callback_data="ac_del_confirm")],
        [InlineKeyboardButton("❌ Отмена",      callback_data="adm:cats")],
    ])
    await query.edit_message_text(
        f"⚠️ Удалить категорию «{cat_name}»{warning}?",
        reply_markup=kb,
    )
    return ADMIN_CAT_DEL_CONFIRM


async def cat_del_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    cat_id = context.user_data.pop("ac_id")
    await delete_category(cat_id)
    await query.edit_message_text("✅ Категория удалена.", reply_markup=_CAT_MENU_KB)
    return ADMIN_CAT_MENU


# ── Cancel ───────────────────────────────────────────────────────────────────

async def admin_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    for key in ("np", "ep", "dp_id", "ac_id"):
        context.user_data.pop(key, None)
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text("Панель закрыта.")
    else:
        await update.message.reply_text("Панель закрыта.")
    return ConversationHandler.END
