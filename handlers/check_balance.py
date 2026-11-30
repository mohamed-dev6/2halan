import time
import threading
from core.config import bot, ADMIN_ID, user_states
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from Halan.get_balance import get_total_balance
from core.keyboards import keyboard_main, keyboard_balance
import core.messages as msg

@bot.callback_query_handler(func=lambda call: call.data in ["get_balance_ibrahim", "balance_menu"])
def halan_balance(call):
    user_states.pop(call.from_user.id, None)
    user_id = str(call.from_user.id)

    if call.data == "balance_menu":
        bot.answer_callback_query(call.id)
        try:
            bot.edit_message_text(
                msg.BALANCE_MENU_TITLE,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                parse_mode="HTML",
                reply_markup=keyboard_balance(user_id)
            )
        except Exception as e:
            pass
        return

    if call.data == "get_balance_ibrahim":
        bot.answer_callback_query(call.id)
        
        def fetch_and_animate(chat_id, message_id):
            is_done = [False]
            result = {}

            def fetch_data():
                try:
                    balance, net_balance = get_total_balance()
                    result['net'] = net_balance
                except Exception as e:
                    result['error'] = str(e)
                finally:
                    is_done[0] = True

            threading.Thread(target=fetch_data).start()

            frames = msg.BALANCE_FETCH_ANIMATION_FRAMES
            
            i = 0
            for frame in frames:
                try:
                    bot.edit_message_text(
                        frame,
                        chat_id=chat_id,
                        message_id=message_id,
                        parse_mode="HTML"
                    )
                except:
                    pass
                time.sleep(1.5) 
                
            while not is_done[0]:
                time.sleep(0.5)

            if 'error' in result:
                bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text=msg.BALANCE_FETCH_ERROR,
                    parse_mode="HTML",
                    reply_markup=keyboard_main(user_id)
                )
            else:
                success_msg = msg.get_balance_success_msg(result['net'])
                bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text=success_msg,
                    parse_mode="HTML",
                )
                bot.send_message(call.message.chat.id, "⚙️ <b>القائمة الرئيسية</b> 👇", parse_mode="HTML", reply_markup=keyboard_main(user_id))

        bot.edit_message_text(
            msg.BALANCE_FETCH_START,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="HTML"
        )
        
        threading.Thread(target=fetch_and_animate, args=(call.message.chat.id, call.message.message_id)).start()
