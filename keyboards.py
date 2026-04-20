from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛍 Каталог", callback_data="back:cats")],
        [InlineKeyboardButton("🛒 Корзина", callback_data="back:cart")],
    ])


def categories_keyboard(categories: list[dict]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(c["name"], callback_data=f"cat:{c['id']}")] for c in categories]
    rows.append([InlineKeyboardButton("↩️ Главное меню", callback_data="back:menu")])
    return InlineKeyboardMarkup(rows)


def products_keyboard(products: list[dict], category_id: int) -> InlineKeyboardMarkup:
    rows = []
    for p in products:
        label = f"{p['name']} — {p['price']:.2f}₽"
        if p["stock"] == 0:
            label += " (нет в наличии)"
        rows.append([InlineKeyboardButton(label, callback_data=f"prod:{p['id']}")])
    rows.append([InlineKeyboardButton("↩️ Категории", callback_data="back:cats")])
    return InlineKeyboardMarkup(rows)


def product_detail_keyboard(product_id: int, category_id: int, in_stock: bool) -> InlineKeyboardMarkup:
    rows = []
    if in_stock:
        rows.append([InlineKeyboardButton("➕ Добавить в корзину", callback_data=f"add:{product_id}")])
    rows.append([InlineKeyboardButton("🛒 Корзина", callback_data="back:cart")])
    rows.append([InlineKeyboardButton("↩️ Назад", callback_data=f"back:prods:{category_id}")])
    return InlineKeyboardMarkup(rows)


def cart_keyboard(cart: dict) -> InlineKeyboardMarkup:
    rows = []
    for pid, info in cart.items():
        rows.append([InlineKeyboardButton(
            f"❌ Убрать {info['name']} x{info['qty']}",
            callback_data=f"rm:{pid}",
        )])
    rows.append([InlineKeyboardButton("✅ Оформить заказ", callback_data="checkout")])
    rows.append([InlineKeyboardButton("↩️ Каталог", callback_data="back:cats")])
    return InlineKeyboardMarkup(rows)


def empty_cart_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛍 В каталог", callback_data="back:cats")],
        [InlineKeyboardButton("↩️ Главное меню", callback_data="back:menu")],
    ])


def confirm_order_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Подтвердить заказ", callback_data="confirm")],
        [InlineKeyboardButton("❌ Отмена", callback_data="cancel")],
    ])
