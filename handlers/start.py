from core.config import bot, user_states, ADMIN_ID
from core.utils import notify_admin
from core.keyboards import keyboard_main
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import core.messages as msg

@bot.message_handler(commands=['start'])
def start_handler(message):
    user_states.pop(message.from_user.id, None)
    notify_admin(message.from_user, "/start")

    keyboard = InlineKeyboardMarkup()
    keyboard.add(InlineKeyboardButton("🔥 دخول البوت 🔥", callback_data="login"))
    
    bot.reply_to(message, msg.get_welcome_message(message.from_user.first_name), reply_markup=keyboard)
