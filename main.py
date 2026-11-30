import time
from core.config import bot, ADMIN_ID
from core.utils import get_maintenance_status, is_allowed

@bot.message_handler(func=lambda message: not is_allowed(message.from_user.id))
def block_unauthorized_users(message):
    pass

@bot.callback_query_handler(func=lambda call: not is_allowed(call.from_user.id))
def block_unauthorized_calls(call):
    bot.answer_callback_query(call.id, "❌ البوت مخصص للمدير والشريك فقط.", show_alert=True)
from core.messages import MAINTENANCE_MSG, MAINTENANCE_ALERT
import traceback

@bot.message_handler(func=lambda message: get_maintenance_status() and message.from_user.id != ADMIN_ID)
def maintenance_message(message):
    bot.reply_to(message, MAINTENANCE_MSG)
    
@bot.callback_query_handler(func=lambda call: get_maintenance_status() and call.from_user.id != ADMIN_ID)
def maintenance_callback(call):
    bot.answer_callback_query(call.id, MAINTENANCE_ALERT, show_alert=True)

# Import handlers to register them with the bot
import handlers.start
import handlers.menu
import handlers.inputs
import handlers.input_handler
import handlers.check_balance
import handlers.charge_orange
import handlers.admin_menus
import handlers.total_balance
import handlers.random_game
import handlers.mouled_game
import handlers.ch_we
import handlers.ch_etisalat
import handlers.accounts_manager

from core.auto_scheduler import start_auto_play_scheduler

start_auto_play_scheduler(bot)
print("✅ بوت خدمات الرصيد يعمل الآن ويستمع للرسائل...")
while True:
    try:
        bot.infinity_polling(timeout=60, long_polling_timeout=60)
    except Exception as e:
        print(f"Polling failed: {e}")
        time.sleep(5)
