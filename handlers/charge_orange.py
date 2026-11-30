import math
import threading
from core.config import bot, user_states
from core.task_manager import try_lock_account, unlock_account, is_account_locked
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from Halan.charge_orange import (
    perform_orange_charge,
    get_cached_usable_accounts,
    deduct_cached_balance,
)
from core.keyboards import keyboard_main
from handlers.inputs import get_user_inputs
import core.messages as msg

usable_accounts_cache = {}


def get_accounts_page_markup(usable, page=0):
    markup = InlineKeyboardMarkup(row_width=3)
    per_page = 6
    total_pages = max(1, math.ceil(len(usable) / per_page))
    page = max(0, min(page, total_pages - 1))

    start_idx = page * per_page
    end_idx = start_idx + per_page
    page_accounts = usable[start_idx:end_idx]

    buttons = []
    for num, bal in page_accounts:
        net_bal = f"{bal * 0.7:.2f}"
        prefix = "⏳" if is_account_locked(num) else "💰"
        buttons.append(InlineKeyboardButton(f"{prefix}[{net_bal}]", callback_data=f"sel_acc_{num}"))

    if buttons:
        markup.add(*buttons)

    nav_buttons = []
    if page < total_pages - 1:
        nav_buttons.append(InlineKeyboardButton("التالي ➡️", callback_data=f"ora_page_{page+1}"))
    if page > 0:
        nav_buttons.append(InlineKeyboardButton("⬅️ السابق", callback_data=f"ora_page_{page-1}"))

    if nav_buttons:
        markup.row(*nav_buttons)

    markup.row(
        InlineKeyboardButton("🔄 تحديث الأرصدة", callback_data="ora_refresh"),
        InlineKeyboardButton("🔙 رجوع", callback_data="balance_menu"),
    )
    return markup


@bot.callback_query_handler(func=lambda call: call.data.startswith("ora_page_"))
def orange_page_callback(call):
    user_states.pop(call.from_user.id, None)
    page = int(call.data.replace("ora_page_", ""))
    chat_id = call.message.chat.id

    usable = usable_accounts_cache.get(chat_id, [])
    if not usable:
        bot.answer_callback_query(call.id, msg.CHARGE_ORANGE_SESSION_ENDED, show_alert=True)
        return

    markup = get_accounts_page_markup(usable, page)
    bot.edit_message_text(
        msg.CHARGE_ORANGE_ACCOUNTS_MENU,
        chat_id=chat_id,
        message_id=call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup,
    )


@bot.callback_query_handler(func=lambda call: call.data in ("charge_orange_halan", "ora_refresh"))
def charge_orange_callback(call):
    user_states.pop(call.from_user.id, None)
    force_refresh = call.data == "ora_refresh"
    if force_refresh:
        bot.answer_callback_query(call.id, "🔄 جاري إعادة فحص الأرصدة...")

    try:
        bot.edit_message_text(
            msg.CHARGE_ORANGE_CHECKING,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="HTML",
        )
    except Exception:
        pass

    def fetch_accounts_bg():
        usable = get_cached_usable_accounts(force_refresh=force_refresh)
        usable = [(num, bal) for num, bal in usable if round(bal * 0.7, 2) >= 20]

        if not usable:
            markup = InlineKeyboardMarkup()
            markup.row(
                InlineKeyboardButton("🔄 تحديث الأرصدة", callback_data="ora_refresh"),
                InlineKeyboardButton("🔙 رجوع لقائمة الرصيد", callback_data="balance_menu"),
            )
            bot.edit_message_text(
                msg.CHARGE_ORANGE_NO_BALANCE,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=markup,
            )
            return

        usable_accounts_cache[call.message.chat.id] = usable
        markup = get_accounts_page_markup(usable, 0)

        bot.edit_message_text(
            msg.CHARGE_ORANGE_ACCOUNTS_MENU,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="HTML",
            reply_markup=markup,
        )

    threading.Thread(target=fetch_accounts_bg).start()


@bot.callback_query_handler(func=lambda call: call.data.startswith("sel_acc_"))
def selected_account_callback(call):
    selected_number = call.data.replace("sel_acc_", "")
    if is_account_locked(selected_number):
        bot.answer_callback_query(call.id, "⚠️ هذا الحساب جاري السحب منه حالياً! اختر حساباً آخر.", show_alert=True)
        return

    prompts = msg.CHARGE_ORANGE_PROMPTS
    uid = call.from_user.id

    def final_func(chat_id, inputs):
        process_orange_final(chat_id, uid, inputs, selected_number)

    get_user_inputs(
        chat_id=call.message.chat.id,
        prompts=prompts,
        target_func=final_func,
        message_to_edit_id=call.message.message_id,
        user_id=uid,
        cancel_callback="charge_orange_halan",
    )


def process_orange_final(chat_id, user_id, inputs, selected_account_number):
    number = inputs[0].strip()

    try:
        amount_net = float(inputs[1].strip())
    except ValueError:
        bot.send_message(chat_id, "❌ يرجى إدخال مبلغ صحيح (أرقام فقط).", reply_markup=keyboard_main(user_id))
        return

    if amount_net < 20:
        bot.send_message(chat_id, msg.CHARGE_ORANGE_NO_BALANCE, reply_markup=keyboard_main(user_id))
        return

    gross_amount = f"{amount_net / 0.7:.2f}"

    try:
        loop_count = int(inputs[2].strip())
        if loop_count <= 0:
            raise ValueError
    except ValueError:
        bot.send_message(chat_id, "❌ يرجى إدخال رقم صحيح للتكرار.", reply_markup=keyboard_main(user_id))
        return

    if not try_lock_account(selected_account_number):
        bot.send_message(chat_id, "⚠️ هذا الحساب جاري الشحن منه حالياً في عملية أخرى! انتظر انتهاءها.", reply_markup=keyboard_main(user_id))
        return

    bot.send_message(
        chat_id,
        msg.get_charge_start_msg(number, amount_net, loop_count),
        parse_mode="HTML",
    )

    def perform_and_reply():
        try:
            def prog_cb(m):
                bot.send_message(chat_id, m)

            res = perform_orange_charge(
                selected_account_number, number, gross_amount, loop_count, progress_callback=prog_cb
            )
            if not res["status"]:
                bot.send_message(chat_id, f"❌ فشل: {res.get('message')}", reply_markup=keyboard_main(user_id))
            else:
                successes = res["successful_loops"]
                total = res["total_loops"]
                if successes > 0:
                    deduct_cached_balance(selected_account_number, float(gross_amount) * successes)
                logs_text = "\n".join(res["logs"])
                reply_text = msg.get_charge_success_msg(successes, total, logs_text)
                bot.send_message(chat_id, reply_text, parse_mode="HTML", reply_markup=keyboard_main(user_id))
        finally:
            unlock_account(selected_account_number)

    threading.Thread(target=perform_and_reply).start()
