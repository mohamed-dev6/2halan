from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from core.config import ADMIN_ID, PARTNER_ID

def keyboard_main(user_id):
    user_id = str(user_id)
    keyboard = InlineKeyboardMarkup(row_width=2)
    if user_id == str(PARTNER_ID) or user_id == str(ADMIN_ID):
        keyboard.add(InlineKeyboardButton('💰 الرصيد', callback_data='balance_menu'))
    if user_id == str(ADMIN_ID):
        keyboard.add(
            InlineKeyboardButton('الاسكريبتات', callback_data='halan_scripts'),
            InlineKeyboardButton('⚙️ اعدادت الادمن', callback_data='admin_settings')
        )
        keyboard.add(
            InlineKeyboardButton('🗂 إدارة الحسابات والتوكنات', callback_data='am_main')
        )
    return keyboard

def keyboard_balance(user_id):
    user_id = str(user_id)
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton('💰 معرفة الرصيد', callback_data='get_balance_ibrahim'),
        InlineKeyboardButton('🍊 شحن أورانج', callback_data='charge_orange_halan'),
        InlineKeyboardButton('📱 شحن we', callback_data='charge_we')
    )
    keyboard.add(
        InlineKeyboardButton('🟢 شحن اتصالات', callback_data='charge_etisalat')
    )
    keyboard.add(InlineKeyboardButton('🔙 رجوع للقائمة الرئيسية', callback_data='back_home'))
    return keyboard
