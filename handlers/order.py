from __future__ import annotations
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from database import create_order, check_stock, decrement_stock
from keyboards import confirm_order_keyboard, main_menu_keyboard
from config import ADMIN_CHAT_ID
from states import CHECKOUT_NAME, CHECKOUT_PHONE, CHECKOUT_CONFIRM, VIEWING_CART


def _order_summary(cart: dict) -> str:
    lines = []
    total = 0.0
    for info in cart.values():
        subtotal = info["price"] * info["qty"]
        total += subtotal
        lines.append(f"{info['qty']}x {info['name']} — {subtotal:.2f}₽")
    lines.append(f"\n<b>Итого: {total:.2f}₽</b>")
    return "\n".join(lines)


async def ask_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("📝 Введите ваше имя:")
    return CHECKOUT_NAME


async def receive_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    name = update.message.text.strip()
    if not name:
        await update.message.reply_text("Пожалуйста, введите имя:")
        return CHECKOUT_NAME
    context.user_data["checkout_name"] = name
    await update.message.reply_text("📱 Введите ваш номер телефона:")
    return CHECKOUT_PHONE


async def receive_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    phone = update.message.text.strip()
    if not phone:
        await update.message.reply_text("Пожалуйста, введите номер телефона:")
        return CHECKOUT_PHONE
    context.user_data["checkout_phone"] = phone
    cart: dict = context.user_data.get("cart", {})
    summary = _order_summary(cart)
    text = (
        f"📋 <b>Подтверждение заказа</b>\n\n"
        f"👤 Имя: {context.user_data['checkout_name']}\n"
        f"📱 Телефон: {phone}\n\n"
        f"{summary}"
    )
    await update.message.reply_text(text, reply_markup=confirm_order_keyboard(), parse_mode="HTML")
    return CHECKOUT_CONFIRM


async def confirm_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    cart: dict = context.user_data.get("cart", {})

    for pid, info in cart.items():
        stock = await check_stock(int(pid))
        if stock < info["qty"]:
            available = f"осталось {stock} шт." if stock > 0 else "закончился"
            await query.edit_message_text(
                f"❌ Товар «{info['name']}» {available}. Пожалуйста, обновите корзину.",
                reply_markup=None,
            )
            return VIEWING_CART

    user = query.from_user
    order_id = await create_order(
        user_id=user.id,
        username=user.username,
        customer_name=context.user_data["checkout_name"],
        phone=context.user_data["checkout_phone"],
        cart=cart,
    )

    for pid, info in cart.items():
        await decrement_stock(int(pid), info["qty"])

    summary = _order_summary(cart)
    admin_text = (
        f"🔔 <b>НОВЫЙ ЗАКАЗ #{order_id}</b>\n\n"
        f"👤 @{user.username or 'нет username'} (id: {user.id})\n"
        f"Имя: {context.user_data['checkout_name']}\n"
        f"Телефон: {context.user_data['checkout_phone']}\n\n"
        f"{summary}"
    )
    try:
        await context.bot.send_message(chat_id=ADMIN_CHAT_ID, text=admin_text, parse_mode="HTML")
    except Exception:
        pass

    context.user_data.clear()
    await query.edit_message_text(
        f"🎉 <b>Заказ #{order_id} принят!</b>\n\n"
        "Наш менеджер свяжется с вами в ближайшее время.\n\n"
        "Нажмите /start чтобы вернуться в меню.",
        parse_mode="HTML",
    )
    return ConversationHandler.END


async def cancel_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data.clear()
    await query.edit_message_text(
        "❌ Заказ отменён.\n\nНажмите /start чтобы начать заново.",
    )
    return ConversationHandler.END
