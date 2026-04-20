from telegram import Update
from telegram.ext import ContextTypes
from database import get_product
from keyboards import cart_keyboard, empty_cart_keyboard
from states import VIEWING_CART, VIEWING_PRODUCT


def _cart_text(cart: dict) -> str:
    if not cart:
        return "🛒 Ваша корзина пуста."
    lines = ["🛒 <b>Ваша корзина:</b>\n"]
    total = 0.0
    for info in cart.values():
        subtotal = info["price"] * info["qty"]
        total += subtotal
        lines.append(f"• {info['name']} x{info['qty']} — {subtotal:.2f}₽")
    lines.append(f"\n<b>Итого: {total:.2f}₽</b>")
    return "\n".join(lines)


async def add_to_cart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    product_id = int(query.data.split(":")[1])
    product = await get_product(product_id)
    if not product or product["stock"] == 0:
        await query.answer("Товар недоступен.", show_alert=True)
        return VIEWING_PRODUCT

    cart: dict = context.user_data.setdefault("cart", {})
    pid_key = str(product_id)
    if pid_key in cart:
        cart[pid_key]["qty"] += 1
    else:
        cart[pid_key] = {"name": product["name"], "price": product["price"], "qty": 1}

    await query.answer(f"✅ {product['name']} добавлен в корзину!")
    return VIEWING_PRODUCT


async def show_cart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    cart: dict = context.user_data.get("cart", {})
    text = _cart_text(cart)
    keyboard = cart_keyboard(cart) if cart else empty_cart_keyboard()
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode="HTML")
    return VIEWING_CART


async def remove_from_cart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    product_id = query.data.split(":")[1]
    cart: dict = context.user_data.get("cart", {})
    cart.pop(product_id, None)
    text = _cart_text(cart)
    keyboard = cart_keyboard(cart) if cart else empty_cart_keyboard()
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode="HTML")
    return VIEWING_CART
