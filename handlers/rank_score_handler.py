from core.config import bot, ADMIN_ID
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from Halan.rank_score import rank_score
import core.messages as msg
from handlers.admin_menus import halan_scripts_board

@bot.callback_query_handler(func=lambda call: call.data == 'rank_score')
def rank_score_callback(call):
    user_id = call.from_user.id
    if user_id != ADMIN_ID:
        bot.answer_callback_query(call.id, msg.ADMIN_COMMAND_ONLY, show_alert=True)
        return
        
    m = rank_score("Halan/accountsV2.json")
    bot.edit_message_text(
        f'<blockquote expandable>{m}</blockquote>',
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML"
    )
    bot.send_message(call.message.chat.id, msg.HALAN_SCRIPTS_TITLE, reply_markup=halan_scripts_board())
