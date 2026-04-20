from telegram import Update
from telegram.ext import ContextTypes
from database import get_product
from keyboards import product_detail_keyboard
from states import VIEWING_PRODUCT


async def show_product(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    product_id = int(query.data.split(":")[1])
    product = await get_product(product_id)
    if not product:
        await query.answer("Товар не найден.", show_alert=True)
        return VIEWING_PRODUCT

    context.user_data["current_product"] = product_id
    stock_label = f"✅ В наличии: {product['stock']} шт." if product["stock"] > 0 else "❌ Нет в наличии"
    text = (
        f"<b>{product['name']}</b>\n\n"
        f"{product['description']}\n\n"
        f"💰 Цена: <b>{product['price']:.2f}₽</b>\n"
        f"{stock_label}"
    )
    category_id = context.user_data.get("current_category", 0)
    await query.edit_message_text(
        text,
        reply_markup=product_detail_keyboard(product_id, category_id, product["stock"] > 0),
        parse_mode="HTML",
    )
    return VIEWING_PRODUCT
