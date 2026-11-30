import html
import importlib.util
import os
import threading
from core.config import bot, user_states, ADMIN_ID
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from Halan.utils import load_accounts, filter_active_accounts

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOULED_SCRIPT_PATH = os.path.join(BASE_DIR, "Halan", "mouled.py")


@bot.callback_query_handler(
    func=lambda call: call.data in ["mouled_game", "start_mouled_custom", "start_mouled_all", "stop_mouled_game"]
    or call.data.startswith("start_mouled_day_")
)
def mouled_game_handler(call):
    user_id = call.from_user.id
    if user_id != ADMIN_ID:
        bot.answer_callback_query(call.id, "❌ مخصص للأدمن فقط!", show_alert=True)
        return

    if call.data == "stop_mouled_game":
        from core.task_manager import request_stop_game
        if request_stop_game("mouled_game"):
            bot.answer_callback_query(call.id, "⏹ تم إرسال طلب الإيقاف، سيتوقف بعد الحساب الحالي!", show_alert=True)
        else:
            bot.answer_callback_query(call.id, "ℹ️ اللعبة متوقفة بالفعل.", show_alert=False)
        return

    if call.data == "mouled_game":
        user_states.pop(user_id, None)
        bot.edit_message_text(
            "⏳ <b>جاري تحميل وفحص الحسابات المفعلة...</b>",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="HTML"
        )

        def load_and_show():
            try:
                accs = load_accounts(flatten=False)
                board = InlineKeyboardMarkup(row_width=1)

                if accs and isinstance(accs, dict):
                    groups = []
                    for g_name, g_accs in accs.items():
                        if isinstance(g_accs, dict):
                            active_accs = filter_active_accounts(g_accs)
                            groups.append((g_name, len(active_accs), len(g_accs)))

                    total_active = sum(act for _, act, _ in groups)
                    total_all = sum(tot for _, _, tot in groups)

                    current_idx = 1
                    group_ranges = []
                    for g_name, active_count, total_in_g in groups:
                        if active_count > 0:
                            group_ranges.append({
                                'name': g_name,
                                'count': active_count,
                                'total': total_in_g,
                                'start': current_idx,
                                'end': current_idx + active_count - 1
                            })
                            current_idx += active_count
                        else:
                            group_ranges.append({
                                'name': g_name,
                                'count': 0,
                                'total': total_in_g,
                                'start': 0,
                                'end': 0
                            })

                    for day_idx, excluded_group in enumerate(group_ranges, 1):
                        included = [
                            g for g in group_ranges
                            if g['name'] != excluded_group['name'] and g['count'] > 0
                        ]
                        play_count = sum(g['count'] for g in included)

                        merged_ranges = []
                        if included:
                            c_start = included[0]['start']
                            c_end = included[0]['end']

                            for g in included[1:]:
                                if g['start'] == c_end + 1:
                                    c_end = g['end']
                                else:
                                    merged_ranges.append(f"[{c_start}]➞[{c_end}]")
                                    c_start = g['start']
                                    c_end = g['end']
                            merged_ranges.append(f"[{c_start}]➞[{c_end}]")

                        range_str = " | ".join(merged_ranges) if merged_ranges else "لا يوجد"
                        btn_text = f"📅 Day {day_idx} • {range_str} ({play_count} حساب)"
                        cb_data = f"start_mouled_day_{excluded_group['name']}"
                        board.add(InlineKeyboardButton(btn_text, callback_data=cb_data))

                    if total_active > 0:
                        board.add(
                            InlineKeyboardButton(
                                f"🚀 تشغيل الكل ({total_active} حساب مفعل)",
                                callback_data='start_mouled_all'
                            )
                        )

                    groups_summary = "\n".join(
                        f"• <b>{html.escape(g['name'])}:</b> 🟢 <code>{g['count']}</code> مفعل من <code>{g['total']}</code>"
                        for g in group_ranges
                    )
                    header_text = (
                        "━━━━━━━━━━━━━━━\n"
                        "🎰 <b>حظك حالا (المولد)</b>\n"
                        "━━━━━━━━━━━━━━━\n"
                        f"📊 <b>الحسابات المفعلة:</b> <b>{total_active}</b> من أصل <b>{total_all}</b>\n\n"
                        f"{groups_summary}\n"
                        "━━━━━━━━━━━━━━━\n"
                        "اختر نظام التشغيل المطلوب 👇"
                    )
                else:
                    board.add(InlineKeyboardButton("❌ لا توجد حسابات", callback_data='ignore'))
                    header_text = "❌ تعذر جلب الحسابات من السيرفر."

                board.add(InlineKeyboardButton('✍️ تحديد مخصص بالأرقام', callback_data='start_mouled_custom'))
                board.add(InlineKeyboardButton('🔙 رجوع', callback_data='halan_scripts'))

                bot.edit_message_text(
                    header_text,
                    call.message.chat.id,
                    call.message.message_id,
                    reply_markup=board,
                    parse_mode="HTML"
                )
            except Exception as e:
                bot.edit_message_text(
                    f"❌ خطأ: <code>{html.escape(str(e))}</code>",
                    call.message.chat.id,
                    call.message.message_id,
                    parse_mode="HTML"
                )

        threading.Thread(target=load_and_show).start()

    elif call.data == "start_mouled_all":
        spec = importlib.util.spec_from_file_location("mouled", MOULED_SCRIPT_PATH)
        mouled = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mouled)
        threading.Thread(
            target=mouled.bot_main_all,
            args=(bot, call.message.chat.id, call.message.message_id)
        ).start()

    elif call.data == "start_mouled_custom":
        user_states[user_id] = {"step": "ask_mouled_custom", "action": "mouled_custom"}
        try:
            accs = filter_active_accounts(load_accounts(flatten=True))
            if not accs:
                bot.edit_message_text(
                    "❌ لا توجد حسابات مفعلة بتوكن حالياً!",
                    call.message.chat.id,
                    call.message.message_id
                )
                return

            total_count = len(accs)
            numbered_list = "\n".join(
                f"<code>[{i}]</code> {num}" for i, num in enumerate(accs.keys(), 1)
            )
            msg_text = (
                "━━━━━━━━━━━━━━━\n"
                "🎰 <b>حظك حالا - تحديد مخصص</b>\n"
                "━━━━━━━━━━━━━━━\n"
                f"• عدد الحسابات المفعلة: <b>{total_count}</b>\n\n"
                f"📋 <b>قائمة الحسابات المفعلة:</b>\n"
                f"<blockquote expandable>{numbered_list}</blockquote>\n\n"
                "أرسل أرقام ترتيب الحسابات التي تريد تشغيلها:\n"
                "• لأرقام محددة: <code>1 3 5</code>\n"
                "• لنطاق أرقام: <code>1-5</code>\n"
                "• مدمج: <code>1-3 5</code>\n"
                "━━━━━━━━━━━━━━━\n"
                "✍️ <i>في انتظار إرسالك للأرقام...</i>"
            )

            back_board = InlineKeyboardMarkup().add(
                InlineKeyboardButton("🔙 رجوع", callback_data="mouled_game")
            )

            bot.edit_message_text(
                msg_text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=back_board,
                parse_mode="HTML"
            )
        except Exception as e:
            bot.edit_message_text(
                f"❌ خطأ: <code>{html.escape(str(e))}</code>",
                call.message.chat.id,
                call.message.message_id,
                parse_mode="HTML"
            )

    elif call.data.startswith("start_mouled_day_"):
        excluded_group = call.data.replace("start_mouled_day_", "")
        spec = importlib.util.spec_from_file_location("mouled", MOULED_SCRIPT_PATH)
        mouled = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mouled)
        threading.Thread(
            target=mouled.bot_main_day,
            args=(excluded_group, bot, call.message.chat.id, call.message.message_id)
        ).start()
