import telebot
import os

# ضبط إعدادات الاتصال لتفادي مشاكل انقطاع الشبكة و Read timed out
telebot.apihelper.READ_TIMEOUT = 90
telebot.apihelper.CONNECT_TIMEOUT = 30
telebot.apihelper.RETRY_ON_ERROR = True

TOKEN = os.getenv('token', "8770085811:AAErm0JTZ6voIbLN8aaPaG8KLkbC_S0QfME")
bot = telebot.TeleBot(TOKEN)

ADMIN_ID = 5611407285
PARTNER_ID = 6510758046
CHANNEL_USERNAME = "@TEAM_EMBRATOR"  



user_states = {}



