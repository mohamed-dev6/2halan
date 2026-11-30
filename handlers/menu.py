from core.config import bot, user_states
from core.utils import notify_admin
from core.keyboards import keyboard_main
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import core.messages as msg

@bot.callback_query_handler(func=lambda call: call.data in ["login", "back", "back_home"])
def menu_navigation(call):
    notify_admin(call.from_user, f"ضغط زر: {call.data}")
    user_id = call.from_user.id
    user_states.pop(user_id, None)

    if call.data == "login" or call.data == "back_home":
        try:
            bot.edit_message_text(
                msg.MAIN_MENU_TEXT,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard_main(user_id)
            )
        except Exception:
            pass
    elif call.data == "back":
        keyboard = InlineKeyboardMarkup()
        keyboard.add(InlineKeyboardButton("🔥 دخول البوت 🔥", callback_data="login"))
        bot.edit_message_text(
            msg.get_welcome_message(call.from_user.first_name),
            call.message.chat.id,
            call.message.message_id,
            reply_markup=keyboard
        )
