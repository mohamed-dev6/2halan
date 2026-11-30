from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from core.config import bot, user_states


def _cancel_markup(cancel_callback: str):
    board = InlineKeyboardMarkup()
    board.add(InlineKeyboardButton("🔙 رجوع / إلغاء", callback_data=cancel_callback))
    return board


def get_user_inputs(
    chat_id,
    prompts,
    target_func,
    step=0,
    collected_inputs=None,
    message_to_edit_id=None,
    user_id=None,
    cancel_callback="balance_menu",
):
    """
    نظام إدخال موحّد مبني على user_states (بدون register_next_step_handler)
    لكي يلغى فوراً وبأمان عند الضغط على أي زر رجوع أو قائمة.
    """
    uid = user_id if user_id is not None else chat_id
    if collected_inputs is None:
        collected_inputs = []

    if not prompts:
        user_states.pop(uid, None)
        target_func(chat_id, collected_inputs)
        return

    user_states[uid] = {
        "action": "multi_step_input",
        "chat_id": chat_id,
        "prompts": list(prompts),
        "target_func": target_func,
        "step": 0,
        "collected_inputs": list(collected_inputs),
        "cancel_callback": cancel_callback,
    }

    markup = _cancel_markup(cancel_callback)
    if message_to_edit_id:
        try:
            bot.edit_message_text(
                prompts[0],
                chat_id,
                message_to_edit_id,
                reply_markup=markup,
                parse_mode="HTML",
            )
            return
        except Exception:
            pass

    bot.send_message(chat_id, prompts[0], reply_markup=markup, parse_mode="HTML")
