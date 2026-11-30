from core.config import bot, user_states, ADMIN_ID
from core.utils import toggle_maintenance_status
from core.contorl_data import get_delays_db, set_delays_db
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from core.keyboards import keyboard_main
import core.messages as msg

def halan_scripts_board():
    board = InlineKeyboardMarkup()
    board.add(InlineKeyboardButton('💰 الرصيد الكلي', callback_data='halan_balance'))
    board.add(InlineKeyboardButton('Random Game (الأسئلة)', callback_data='random_game'))
    board.add(InlineKeyboardButton('🎰 حظك حالا (المولد)', callback_data='mouled_game'))
    board.add(InlineKeyboardButton('🔙 رجوع', callback_data='back_halan'))
    return board

def admin_settings_board():
    board = InlineKeyboardMarkup()
    board.add(InlineKeyboardButton('🗂 إدارة الحسابات والتوكنات', callback_data='am_main'))
    board.add(InlineKeyboardButton('🛠 وضع الصيانة', callback_data='toggle_maintenance'))
    board.add(InlineKeyboardButton('⏱️ وقت انتظار السكربتات', callback_data='delay_settings'))
    board.add(InlineKeyboardButton('🔙 الرئيسية', callback_data='back_home'))
    return board

def get_delay_settings_text():
    delays = get_delays_db()
    g_min, g_max = delays["game_min"], delays["game_max"]
    m_min, m_max = delays["mouled_min"], delays["mouled_max"]
    
    g_text = f"{g_min} ثانية" if g_min == g_max else f"من {g_min} إلى {g_max} ثانية"
    m_text = f"{m_min} ثانية" if m_min == m_max else f"من {m_min} إلى {m_max} ثانية"
    
    return (
        "━━━━━━━━━━━━━━━\n"
        "⏱️ <b>إعدادات وقت الانتظار بين الحسابات</b>\n"
        "━━━━━━━━━━━━━━━\n\n"
        f"🎮 <b>انتظار اللعب (الأسئلة):</b>\n<code>{g_text}</code>\n\n"
        f"🎰 <b>انتظار حظك حالا (المولد):</b>\n<code>{m_text}</code>\n"
        "━━━━━━━━━━━━━━━\n"
        "اختر السكربت المراد تعديل وقته 👇"
    )

def delay_settings_board():
    board = InlineKeyboardMarkup()
    board.add(InlineKeyboardButton('🎮 تعديل انتظار اللعب', callback_data='edit_delay_game'))
    board.add(InlineKeyboardButton('🎰 تعديل انتظار حظك حالا', callback_data='edit_delay_mouled'))
    board.add(InlineKeyboardButton('⚡ تعديل الاثنين معاً', callback_data='edit_delay_both'))
    board.add(InlineKeyboardButton('🔙 رجوع لإعدادات الأدمن', callback_data='admin_settings'))
    return board

def delay_presets_board(target):
    board = InlineKeyboardMarkup(row_width=1)
    board.add(
        InlineKeyboardButton('⚡ سريع (30 - 60 ثانية)', callback_data=f'preset_delay_{target}_30_60'),
        InlineKeyboardButton('⏳ متوسط (60 - 120 ثانية)', callback_data=f'preset_delay_{target}_60_120'),
        InlineKeyboardButton('🛡️ افتراضي/آمن (100 - 156 ثانية)', callback_data=f'preset_delay_{target}_100_156'),
        InlineKeyboardButton('✍️ إدخال مخصص بالثواني', callback_data=f'custom_delay_{target}'),
        InlineKeyboardButton('🔙 رجوع', callback_data='delay_settings')
    )
    return board

@bot.callback_query_handler(func=lambda call: (
    call.data in ["admin_settings", "halan_scripts", "back_halan", "toggle_maintenance", "delay_settings", "edit_delay_game", "edit_delay_mouled", "edit_delay_both"]
    or call.data.startswith("preset_delay_")
    or call.data.startswith("custom_delay_")
))
def admin_menus_handler(call):
    user_id = call.from_user.id
    if user_id != ADMIN_ID:
        bot.answer_callback_query(call.id, msg.ADMIN_COMMAND_ONLY, show_alert=True)
        return
        
    if call.data == "admin_settings":
        if user_id in user_states and user_states[user_id].get("action") == "custom_delay":
            del user_states[user_id]
        try:
            bot.edit_message_text(
                msg.ADMIN_SETTINGS_TITLE,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=admin_settings_board()
            )
        except Exception:
            pass
        
    elif call.data == "halan_scripts":
        try:
            bot.edit_message_text(
                msg.HALAN_SCRIPTS_TITLE,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=halan_scripts_board()
            )
        except Exception:
            pass
        
    elif call.data == "back_halan":
        try:
            bot.edit_message_text(
                msg.MAIN_MENU_TEXT,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard_main(user_id)
            )
        except Exception:
            pass
        
    elif call.data == "toggle_maintenance":
        new_status = toggle_maintenance_status()
        status_text = "✅ تم تفعيل وضع الصيانة" if new_status else "❌ تم تعطيل وضع الصيانة"
        bot.answer_callback_query(call.id, status_text, show_alert=True)

    elif call.data == "delay_settings":
        if user_id in user_states and user_states[user_id].get("action") == "custom_delay":
            del user_states[user_id]
        try:
            bot.edit_message_text(
                get_delay_settings_text(),
                call.message.chat.id,
                call.message.message_id,
                reply_markup=delay_settings_board(),
                parse_mode="HTML"
            )
        except Exception:
            pass

    elif call.data in ["edit_delay_game", "edit_delay_mouled", "edit_delay_both"]:
        target = call.data.replace("edit_delay_", "")
        names = {
            "game": "🎮 اللعب (الأسئلة)",
            "mouled": "🎰 حظك حالا (المولد)",
            "both": "⚡ اللعب وحظك حالا معاً"
        }
        text = (
            "━━━━━━━━━━━━━━━\n"
            f"⏱️ <b>تعديل وقت انتظار:</b> {names.get(target, target)}\n"
            "━━━━━━━━━━━━━━━\n"
            "اختر من الأوقات الجاهزة أو اضغط 'إدخال مخصص' لتحديد وقت من عندك 👇"
        )
        try:
            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=delay_presets_board(target),
                parse_mode="HTML"
            )
        except Exception:
            pass

    elif call.data.startswith("preset_delay_"):
        parts = call.data.split("_")
        target = parts[2]
        min_sec = int(parts[3])
        max_sec = int(parts[4])
        
        set_delays_db(target, min_sec, max_sec)
        bot.answer_callback_query(call.id, "✅ تم حفظ وتحديث وقت الانتظار بنجاح!", show_alert=True)
        try:
            bot.edit_message_text(
                get_delay_settings_text(),
                call.message.chat.id,
                call.message.message_id,
                reply_markup=delay_settings_board(),
                parse_mode="HTML"
            )
        except Exception:
            pass

    elif call.data.startswith("custom_delay_"):
        target = call.data.replace("custom_delay_", "")
        user_states[user_id] = {"action": "custom_delay", "target": target}
        names = {
            "game": "🎮 اللعب",
            "mouled": "🎰 حظك حالا",
            "both": "⚡ اللعب وحظك حالا معاً"
        }
        cancel_board = InlineKeyboardMarkup().add(
            InlineKeyboardButton('🔙 رجوع / إلغاء', callback_data='delay_settings')
        )
        text = (
            f"✍️ <b>إدخال مخصص لـ {names.get(target, target)}</b>:\n\n"
            "أرسل وقت الانتظار بالثواني الآن في رسالة:\n"
            "• اكتب رقم واحد لوقت ثابت (مثال: <code>45</code>)\n"
            "• أو اكتب رقمين لوقت عشوائي (مثال: <code>60 120</code>)\n\n"
            "لإلغاء العملية يمكنك الضغط على الزر بالأسفل أو إرسال: /cancel"
        )
        try:
            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=cancel_board,
                parse_mode="HTML"
            )
        except Exception:
            pass

