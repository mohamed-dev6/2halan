from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from core.config import bot, ADMIN_ID, PARTNER_ID

def is_allowed(user_id):
    return str(user_id) == str(ADMIN_ID) or str(user_id) == str(PARTNER_ID)




import threading

def notify_admin(user, text):
    pass
#    if user.id == ADMIN_ID:
#        return
#    
#    def send_notification():
#        try:
#            bot.send_message(
#                ADMIN_ID,
#                f"📨 رسالة جديدة من:\n"
#                f"👤 الاسم: {user.first_name} (@{user.username})\n"
#                f"🆔 ID: {user.id}\n\n"
#                f"💬 النص: {text}"
#            )
#        except Exception as e:
#            print("خطأ في إرسال إشعار للآدمن:", e)
#
#    # Run in separate thread to not block the user
#    # threading.Thread(target=send_notification).start()

from core.contorl_data import get_maintenance_db, set_maintenance_db

# Memory cache for maintenance status
MAINTENANCE_CACHE = {"status": None}

def get_maintenance_status():
    if MAINTENANCE_CACHE["status"] is None:
        try:
            MAINTENANCE_CACHE["status"] = get_maintenance_db()
        except:
            return False
    return MAINTENANCE_CACHE["status"]

def toggle_maintenance_status():
    current_status = get_maintenance_status()
    new_status = not current_status
    try:
        set_maintenance_db(new_status)
        MAINTENANCE_CACHE["status"] = new_status # Update cache
        return new_status
    except:
        return current_status
