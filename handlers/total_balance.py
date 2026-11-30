import html
import threading
from core.config import bot, ADMIN_ID
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from Halan.Halan import get_balances
import core.messages as msg
from handlers.admin_menus import halan_scripts_board

@bot.callback_query_handler(func=lambda call: call.data == 'halan_balance')
def total_balance_callback(call):
    user_id = call.from_user.id
    if user_id != ADMIN_ID:
        bot.answer_callback_query(call.id, msg.ADMIN_COMMAND_ONLY, show_alert=True)
        return
        
    def send_balances(chat_id):
        try:
            balance_messages = get_balances()
            for m in balance_messages:
                bot.send_message(chat_id, f'<blockquote expandable>{m}</blockquote>', parse_mode="HTML")
            bot.send_message(chat_id, msg.HALAN_SCRIPTS_TITLE, reply_markup=halan_scripts_board())
        except Exception as e:
            print(f"[send_balances ERROR] {e}")
            bot.send_message(chat_id, f"❌ خطأ في جلب الأرصدة:\n<code>{html.escape(str(e))}</code>", parse_mode="HTML")
            
    threading.Thread(target=send_balances, args=(call.message.chat.id,)).start()
