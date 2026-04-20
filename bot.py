from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    MessageHandler,
    filters,
)
from config import BOT_TOKEN
from database import init_db
from states import (
    BROWSING_CATEGORIES, BROWSING_PRODUCTS, VIEWING_PRODUCT,
    VIEWING_CART, CHECKOUT_NAME, CHECKOUT_PHONE, CHECKOUT_CONFIRM,
    ADMIN_MENU,
    ADMIN_ADD_CAT, ADMIN_ADD_CAT_NEW, ADMIN_ADD_NAME, ADMIN_ADD_DESC,
    ADMIN_ADD_PRICE, ADMIN_ADD_STOCK,
    ADMIN_EDIT_CAT, ADMIN_EDIT_PROD, ADMIN_EDIT_FIELD, ADMIN_EDIT_VAL,
    ADMIN_DEL_CAT, ADMIN_DEL_PROD, ADMIN_DEL_CONFIRM,
    ADMIN_CAT_MENU, ADMIN_CAT_ADD_NAME,
    ADMIN_CAT_RENAME_SELECT, ADMIN_CAT_RENAME_ENTER,
    ADMIN_CAT_DEL_SELECT, ADMIN_CAT_DEL_CONFIRM,
)
from handlers.start import cmd_start
from handlers.catalog import show_categories, select_category, back_to_products, back_to_menu
from handlers.product import show_product
from handlers.cart import add_to_cart, show_cart, remove_from_cart
from handlers.order import ask_name, receive_name, receive_phone, confirm_order, cancel_order
from handlers.admin import (
    cmd_admin, menu_route, admin_cancel,
    add_choose_cat, add_new_cat_name, add_prod_name, add_prod_desc, add_prod_price, add_prod_stock,
    edit_choose_cat, edit_choose_prod, edit_choose_field, edit_enter_value,
    del_choose_cat, del_choose_prod, del_confirm,
    cat_add_name, cat_rename_select, cat_rename_enter,
    cat_del_select, cat_del_confirm,
)

_txt = filters.TEXT & ~filters.COMMAND


async def post_init(application):
    await init_db()


def main():
    app = ApplicationBuilder().token(BOT_TOKEN).post_init(post_init).build()

    # ── User conversation ────────────────────────────────────────────────────
    user_conv = ConversationHandler(
        entry_points=[CommandHandler("start", cmd_start)],
        states={
            BROWSING_CATEGORIES: [
                CallbackQueryHandler(show_categories, pattern="^back:cats$"),
                CallbackQueryHandler(select_category, pattern="^cat:"),
                CallbackQueryHandler(show_cart, pattern="^back:cart$"),
                CallbackQueryHandler(back_to_menu, pattern="^back:menu$"),
            ],
            BROWSING_PRODUCTS: [
                CallbackQueryHandler(show_categories, pattern="^back:cats$"),
                CallbackQueryHandler(show_product, pattern="^prod:"),
                CallbackQueryHandler(back_to_menu, pattern="^back:menu$"),
            ],
            VIEWING_PRODUCT: [
                CallbackQueryHandler(add_to_cart, pattern="^add:"),
                CallbackQueryHandler(show_cart, pattern="^back:cart$"),
                CallbackQueryHandler(back_to_products, pattern="^back:prods:"),
                CallbackQueryHandler(show_categories, pattern="^back:cats$"),
            ],
            VIEWING_CART: [
                CallbackQueryHandler(remove_from_cart, pattern="^rm:"),
                CallbackQueryHandler(ask_name, pattern="^checkout$"),
                CallbackQueryHandler(show_categories, pattern="^back:cats$"),
                CallbackQueryHandler(back_to_menu, pattern="^back:menu$"),
            ],
            CHECKOUT_NAME:    [MessageHandler(_txt, receive_name)],
            CHECKOUT_PHONE:   [MessageHandler(_txt, receive_phone)],
            CHECKOUT_CONFIRM: [
                CallbackQueryHandler(confirm_order, pattern="^confirm$"),
                CallbackQueryHandler(cancel_order,  pattern="^cancel$"),
            ],
        },
        fallbacks=[CommandHandler("start", cmd_start)],
        per_message=False,
    )

    # ── Admin conversation ───────────────────────────────────────────────────
    back_to_adm_menu = CallbackQueryHandler(menu_route, pattern="^adm:back_menu$")

    admin_conv = ConversationHandler(
        entry_points=[CommandHandler("admin", cmd_admin)],
        states={
            ADMIN_MENU: [
                CallbackQueryHandler(menu_route, pattern="^adm:"),
            ],
            ADMIN_ADD_CAT: [
                CallbackQueryHandler(add_choose_cat, pattern="^ap_cat:"),
                back_to_adm_menu,
            ],
            ADMIN_ADD_CAT_NEW: [MessageHandler(_txt, add_new_cat_name)],
            ADMIN_ADD_NAME:    [MessageHandler(_txt, add_prod_name)],
            ADMIN_ADD_DESC:    [MessageHandler(_txt, add_prod_desc)],
            ADMIN_ADD_PRICE:   [MessageHandler(_txt, add_prod_price)],
            ADMIN_ADD_STOCK:   [MessageHandler(_txt, add_prod_stock)],

            ADMIN_EDIT_CAT: [
                CallbackQueryHandler(edit_choose_cat, pattern="^ep_cat:"),
                back_to_adm_menu,
            ],
            ADMIN_EDIT_PROD: [
                CallbackQueryHandler(edit_choose_prod, pattern="^ep_prod:"),
                back_to_adm_menu,
            ],
            ADMIN_EDIT_FIELD: [
                CallbackQueryHandler(edit_choose_field, pattern="^ep_field:"),
                back_to_adm_menu,
            ],
            ADMIN_EDIT_VAL: [MessageHandler(_txt, edit_enter_value)],

            ADMIN_DEL_CAT: [
                CallbackQueryHandler(del_choose_cat, pattern="^dp_cat:"),
                back_to_adm_menu,
            ],
            ADMIN_DEL_PROD: [
                CallbackQueryHandler(del_choose_prod, pattern="^dp_prod:"),
                back_to_adm_menu,
            ],
            ADMIN_DEL_CONFIRM: [
                CallbackQueryHandler(del_confirm, pattern="^dp_confirm$"),
                back_to_adm_menu,
            ],

            ADMIN_CAT_MENU: [
                CallbackQueryHandler(menu_route, pattern="^adm:"),
            ],
            ADMIN_CAT_ADD_NAME:     [MessageHandler(_txt, cat_add_name)],
            ADMIN_CAT_RENAME_SELECT: [
                CallbackQueryHandler(cat_rename_select, pattern="^ac_rename:"),
                CallbackQueryHandler(menu_route, pattern="^adm:cats$"),
            ],
            ADMIN_CAT_RENAME_ENTER: [MessageHandler(_txt, cat_rename_enter)],
            ADMIN_CAT_DEL_SELECT: [
                CallbackQueryHandler(cat_del_select, pattern="^ac_del:"),
                CallbackQueryHandler(menu_route, pattern="^adm:cats$"),
            ],
            ADMIN_CAT_DEL_CONFIRM: [
                CallbackQueryHandler(cat_del_confirm, pattern="^ac_del_confirm$"),
                CallbackQueryHandler(menu_route, pattern="^adm:cats$"),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", admin_cancel),
            CommandHandler("admin", cmd_admin),
        ],
        per_message=False,
    )

    app.add_handler(admin_conv)
    app.add_handler(user_conv)
    print("Bot started.")
    app.run_polling()


if __name__ == "__main__":
    main()
