import html
import importlib.util
import threading
from core.config import bot, user_states, ADMIN_ID
from core.contorl_data import (
    format_time_ar,
    get_auto_play_settings,
    get_egypt_date_str,
    get_egypt_hhmm_str,
    get_random_day_state,
    update_auto_play_settings,
)
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import core.messages as msg
from Halan.utils import load_accounts, filter_active_accounts
import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUESTIONS_CACHE_FILE = os.path.join(BASE_DIR, "Halan", "questions_cache.json")
RANDOM_SCRIPT_PATH = os.path.join(BASE_DIR, "Halan", "randomv2.0.py")


def _get_cache_count():
    try:
        from Halan.utils import fetch_questions_bank_count
        remote_count = fetch_questions_bank_count()
        if isinstance(remote_count, int):
            return remote_count
    except Exception:
        pass
    try:
        if os.path.exists(QUESTIONS_CACHE_FILE):
            with open(QUESTIONS_CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return len(data)
    except Exception:
        pass
    return 0


def render_auto_play_menu(chat_id, message_id):
    ap = get_auto_play_settings()
    enabled = bool(ap.get("enabled"))
    ask_before = bool(ap.get("ask_before_start", True))
    start_t = str(ap.get("start_time") or "15:00")
    fallback_t = str(ap.get("fallback_time") or "23:00")

    status_str = "🟢 مفعل" if enabled else "🔴 متوقف"
    mode_str = "✋ يسألني قبل ما يبدأ" if ask_before else "⚡ يبدأ فوراً بدون سؤال"

    fallback_line = (
        f"🕚 <b>البدء لو لم ترد:</b> <code>{format_time_ar(fallback_t)}</code> (<code>{fallback_t}</code>)\n"
        if ask_before else
        f"🕚 <b>البدء الاحتياطي:</b> <i>غير مستخدم في الوضع الفوري</i>\n"
    )

    text = (
        "━━━━━━━━━━━━━━━\n"
        "🤖 <b>إعدادات اللعب التلقائي (Random Game)</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"• <b>الحالة:</b> {status_str}\n"
        f"• <b>نظام البدء:</b> {mode_str}\n"
        f"⏰ <b>الموعد اليومي:</b> <code>{format_time_ar(start_t)}</code> (<code>{start_t}</code>)\n"
        f"{fallback_line}"
        "━━━━━━━━━━━━━━━\n"
        "اضغط على أي خيار لتعديله 👇"
    )

    board = InlineKeyboardMarkup(row_width=2)
    toggle_enable_label = "🔴 إيقاف اللعب التلقائي" if enabled else "🟢 تفعيل اللعب التلقائي"
    toggle_mode_label = (
        "🔄 تحويل لـ: ⚡ يبدأ فوراً"
        if ask_before else
        "🔄 تحويل لـ: ✋ يسألني الأول"
    )
    board.row(InlineKeyboardButton(toggle_enable_label, callback_data="ap_toggle_enable"))
    board.row(InlineKeyboardButton(toggle_mode_label, callback_data="ap_toggle_mode"))
    board.row(
        InlineKeyboardButton(f"⏰ الموعد ({format_time_ar(start_t)})", callback_data="ap_set_start"),
        InlineKeyboardButton(f"🕚 عدم الرد ({format_time_ar(fallback_t)})", callback_data="ap_set_fallback"),
    )
    board.row(InlineKeyboardButton("🔙 رجوع للعبة الأسئلة", callback_data="random_game"))

    try:
        bot.edit_message_text(text, chat_id, message_id, reply_markup=board, parse_mode="HTML")
    except Exception:
        pass


def _apply_auto_time_change(field: str, new_hhmm: str):
    """يتحقق من منطقية المواعيد ويحفظ الوقت الجديد بأمان."""
    ap = get_auto_play_settings()
    ask_before = bool(ap.get("ask_before_start", True))
    cur_start = str(ap.get("start_time") or "15:00")
    cur_fallback = str(ap.get("fallback_time") or "23:00")

    if field == "start_time":
        if ask_before and new_hhmm >= cur_fallback:
            return False, f"❌ الموعد الأساسي ({format_time_ar(new_hhmm)}) يجب أن يكون قبل موعد عدم الرد ({format_time_ar(cur_fallback)})! عدّل موعد عدم الرد أولاً."
        now_hhmm = get_egypt_hhmm_str()
        updates = {"start_time": new_hhmm}
        if not ask_before and new_hhmm >= cur_fallback and new_hhmm < "23:59":
            updates["fallback_time"] = "23:59"
        if new_hhmm > now_hhmm:
            updates["asked_date"] = None
            updates["auto_started_date"] = None
            updates["skipped_date"] = None
        elif bool(ap.get("enabled")) and not ask_before and now_hhmm >= new_hhmm:
            updates["auto_started_date"] = get_egypt_date_str()
        update_auto_play_settings(**updates)
        return True, f"✅ تم ضبط الموعد اليومي على {format_time_ar(new_hhmm)}"

    if field == "fallback_time":
        if new_hhmm <= cur_start:
            return False, f"❌ موعد البدء عند عدم الرد ({format_time_ar(new_hhmm)}) يجب أن يكون بعد الموعد الأساسي ({format_time_ar(cur_start)})!"
        now_hhmm = get_egypt_hhmm_str()
        updates = {"fallback_time": new_hhmm}
        if new_hhmm > now_hhmm:
            updates["auto_started_date"] = None
            updates["skipped_date"] = None
        elif bool(ap.get("enabled")) and bool(ap.get("ask_before_start", True)) and now_hhmm >= new_hhmm:
            updates["auto_started_date"] = get_egypt_date_str()
        update_auto_play_settings(**updates)
        return True, f"✅ تم ضبط موعد عدم الرد على {format_time_ar(new_hhmm)}"

    return False, "❌ حقل غير معروف"


@bot.callback_query_handler(
    func=lambda call: call.data in [
        "random_game",
        "start_random_custom",
        "start_random_all",
        "stop_random_game",
        "ap_menu",
        "ap_toggle_enable",
        "ap_toggle_mode",
        "ap_set_start",
        "ap_set_fallback",
    ]
    or call.data.startswith(("start_random_day_", "ap_preset_", "ap_confirm:", "ap_skip:"))
)
def random_game_handler(call):
    user_id = call.from_user.id
    if user_id != ADMIN_ID:
        bot.answer_callback_query(call.id, msg.ADMIN_COMMAND_ONLY, show_alert=True)
        return

    if call.data == "stop_random_game":
        from core.task_manager import request_stop_game
        if request_stop_game("random_game"):
            # منع المجدول التلقائي من إعادة تشغيل اللعبة في نفس الليلة بعد الإيقاف اليدوي
            update_auto_play_settings(skipped_date=get_egypt_date_str())
            bot.answer_callback_query(call.id, "⏹ تم إرسال طلب الإيقاف، سيتوقف بعد الحساب الحالي!", show_alert=True)
        else:
            bot.answer_callback_query(call.id, "ℹ️ اللعبة متوقفة بالفعل.", show_alert=False)
        return

    if call.data == "ap_menu":
        user_states.pop(user_id, None)
        bot.answer_callback_query(call.id)
        render_auto_play_menu(call.message.chat.id, call.message.message_id)
        return

    if call.data == "ap_toggle_enable":
        user_states.pop(user_id, None)
        ap = get_auto_play_settings()
        new_enabled = not bool(ap.get("enabled"))
        updates = {"enabled": new_enabled}
        alert_msg = "🔴 تم إيقاف اللعب التلقائي."
        if new_enabled:
            now_hhmm = get_egypt_hhmm_str()
            today_str = get_egypt_date_str()
            ask_before = bool(ap.get("ask_before_start", True))
            cutoff = str(ap.get("fallback_time") or "23:00") if ask_before else str(ap.get("start_time") or "15:00")
            if now_hhmm >= cutoff:
                updates["auto_started_date"] = today_str
                alert_msg = "✅ تم تفعيل التلقائي! (مرّ موعد اليوم، سيبدأ تلقائياً من الغد أو عدّل الموعد لوقت قادم الليلة)"
            else:
                updates["skipped_date"] = None
                updates["auto_started_date"] = None
                alert_msg = "✅ تم تفعيل اللعب التلقائي بنجاح!"
        update_auto_play_settings(**updates)
        bot.answer_callback_query(call.id, alert_msg, show_alert=new_enabled and "مرّ موعد" in alert_msg)
        render_auto_play_menu(call.message.chat.id, call.message.message_id)
        return

    if call.data == "ap_toggle_mode":
        user_states.pop(user_id, None)
        ap = get_auto_play_settings()
        new_ask = not bool(ap.get("ask_before_start", True))
        cur_start = str(ap.get("start_time") or "15:00")
        cur_fallback = str(ap.get("fallback_time") or "23:00")
        updates = {"ask_before_start": new_ask}
        if new_ask and cur_start >= cur_fallback:
            updates["start_time"] = "15:00"
            updates["fallback_time"] = "23:00"
        if not new_ask and bool(ap.get("enabled")):
            now_hhmm = get_egypt_hhmm_str()
            if now_hhmm >= cur_start:
                updates["auto_started_date"] = get_egypt_date_str()
        update_auto_play_settings(**updates)
        mode_toast = "✋ سيسألك قبل البدء" if new_ask else "⚡ سيبدأ فوراً بدون سؤال في الموعد المحدد"
        bot.answer_callback_query(call.id, mode_toast, show_alert=False)
        render_auto_play_menu(call.message.chat.id, call.message.message_id)
        return

    if call.data in ("ap_set_start", "ap_set_fallback"):
        is_start = call.data == "ap_set_start"
        field = "start_time" if is_start else "fallback_time"
        user_states[user_id] = {
            "action": "ap_custom_time",
            "field": field,
            "message_id": call.message.message_id,
        }
        board = InlineKeyboardMarkup(row_width=2)
        if is_start:
            presets = [("01:00 م", "13:00"), ("03:00 م", "15:00"), ("06:00 م", "18:00"), ("09:00 م", "21:00")]
            title_str = "⏰ <b>تحديد الموعد اليومي الأساسي (توقيت مصر)</b>"
        else:
            presets = [("10:00 م", "22:00"), ("10:30 م", "22:30"), ("11:00 م", "23:00"), ("11:30 م", "23:30")]
            title_str = "🕚 <b>تحديد موعد البدء التلقائي عند عدم الرد</b>"

        preset_btns = [
            InlineKeyboardButton(lbl, callback_data=f"ap_preset_{field}_{val}")
            for lbl, val in presets
        ]
        for i in range(0, len(preset_btns), 2):
            board.row(*preset_btns[i:i + 2])
        board.row(InlineKeyboardButton("🔙 رجوع لإعدادات التلقائي", callback_data="ap_menu"))

        prompt = (
            "━━━━━━━━━━━━━━━\n"
            f"{title_str}\n"
            "━━━━━━━━━━━━━━━\n"
            "اختر من الأوقات الجاهزة بالأسفل، أو <b>أرسل الوقت في الشات</b> بأي صيغة:\n"
            "• مثل: <code>15:30</code> أو <code>23:00</code>\n"
            "• أو مثل: <code>3:30 م</code> أو <code>11 م</code>"
        )
        bot.answer_callback_query(call.id)
        bot.edit_message_text(prompt, call.message.chat.id, call.message.message_id, reply_markup=board, parse_mode="HTML")
        return

    if call.data.startswith("ap_preset_"):
        user_states.pop(user_id, None)
        # ap_preset_start_time_15:00 or ap_preset_fallback_time_23:00
        rest = call.data[len("ap_preset_"):]
        field, val = rest.rsplit("_", 1)
        ok, toast = _apply_auto_time_change(field, val)
        bot.answer_callback_query(call.id, toast, show_alert=not ok)
        if ok:
            render_auto_play_menu(call.message.chat.id, call.message.message_id)
        return

    if call.data.startswith("ap_confirm:"):
        cb_date = call.data.split(":", 1)[1]
        today_str = get_egypt_date_str()
        if cb_date != today_str:
            bot.answer_callback_query(call.id, "⚠️ هذا الإشعار من يوم سابق وانتهت صلاحيته!", show_alert=True)
            return
        from core.task_manager import is_game_running
        ap_cur = get_auto_play_settings()
        if is_game_running("random_game") or ap_cur.get("auto_started_date") == today_str:
            bot.answer_callback_query(call.id, "⚠️ لعبة الأسئلة تعمل بالفعل أو تم تأكيدها!", show_alert=True)
            return
        day_state = get_random_day_state()
        if day_state.get("last_date") == today_str and isinstance(day_state.get("last_day_idx"), int):
            bot.answer_callback_query(call.id, "✅ تم لعب دور اليوم بالفعل!", show_alert=True)
            return

        update_auto_play_settings(auto_started_date=today_str, prompt_msg_id=None)
        bot.answer_callback_query(call.id, "🚀 جاري بدء دور اليوم...")

        def _confirm_run():
            from core.auto_scheduler import resolve_next_day_target, launch_scheduled_random_game
            day_idx, excluded_group, play_count = resolve_next_day_target()
            if not excluded_group or play_count <= 0:
                update_auto_play_settings(auto_started_date=None)
                bot.send_message(call.message.chat.id, "❌ تعذر جلب الحسابات المفعلة لبدء اللعبة.")
                return
            launch_scheduled_random_game(
                bot,
                excluded_group,
                day_idx,
                "▶️ <b>تم تأكيد بدء اللعب التلقائي</b>",
                reuse_msg_id=call.message.message_id,
            )

        threading.Thread(target=_confirm_run, daemon=True).start()
        return

    if call.data.startswith("ap_skip:"):
        cb_date = call.data.split(":", 1)[1]
        today_str = get_egypt_date_str()
        if cb_date != today_str:
            bot.answer_callback_query(call.id, "⚠️ هذا الإشعار من يوم سابق!", show_alert=True)
            return
        ap = update_auto_play_settings(skipped_date=today_str, prompt_msg_id=None)
        fb_str = format_time_ar(ap.get("fallback_time") or "23:00")
        bot.answer_callback_query(call.id, "✖️ تم تخطي اللعب التلقائي لليوم.")
        try:
            bot.edit_message_text(
                f"✖️ <b>تم تخطي اللعب التلقائي لليوم ({today_str}).</b>\n"
                f"<i>(لن يبدأ تلقائياً الساعة {fb_str} اليوم، ويمكنك اللعب يدوياً في أي وقت).</i>",
                call.message.chat.id,
                call.message.message_id,
                parse_mode="HTML",
            )
        except Exception:
            pass
        return

    if call.data == "random_game":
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

                    day_state = get_random_day_state()
                    today_str = get_egypt_date_str()
                    last_day_idx = day_state.get("last_day_idx")
                    last_date = day_state.get("last_date")
                    last_time = day_state.get("last_time")
                    num_groups = len(group_ranges)

                    if isinstance(last_day_idx, int) and 1 <= last_day_idx <= num_groups:
                        next_day_idx = (last_day_idx % num_groups) + 1
                    else:
                        next_day_idx = 1

                    played_today = (last_date == today_str) and isinstance(last_day_idx, int)

                    if num_groups > 0 and not played_today:
                        suggested_group = group_ranges[next_day_idx - 1]
                        board.add(
                            InlineKeyboardButton(
                                f"⚡ تشغيل دور اليوم • Day {next_day_idx}",
                                callback_data=f"start_random_day_{suggested_group['name']}"
                            )
                        )

                    day_buttons = []
                    table_lines = []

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
                                    merged_ranges.append(f"{c_start}-{c_end}")
                                    c_start = g['start']
                                    c_end = g['end']
                            merged_ranges.append(f"{c_start}-{c_end}")

                        range_str = " , ".join(merged_ranges) if merged_ranges else "-"

                        if played_today and day_idx == last_day_idx:
                            btn_prefix = "✅ "
                            row_mark = "✓"
                        elif played_today and day_idx == next_day_idx:
                            btn_prefix = "⏭ "
                            row_mark = "→"
                        elif not played_today and day_idx == next_day_idx:
                            btn_prefix = "⭐ "
                            row_mark = "★"
                        else:
                            btn_prefix = ""
                            row_mark = " "

                        table_lines.append(f"{row_mark} Day {day_idx} : [{range_str}]")
                        btn_text = f"{btn_prefix}Day {day_idx} ({play_count})"
                        cb_data = f"start_random_day_{excluded_group['name']}"
                        day_buttons.append(InlineKeyboardButton(btn_text, callback_data=cb_data))

                    for i in range(0, len(day_buttons), 2):
                        board.row(*day_buttons[i:i + 2])

                    action_row = []
                    if total_active > 0:
                        action_row.append(
                            InlineKeyboardButton(
                                f"🚀 الكل ({total_active})",
                                callback_data="start_random_all"
                            )
                        )
                    action_row.append(
                        InlineKeyboardButton("✍️ مخصص", callback_data="start_random_custom")
                    )
                    board.row(*action_row)
                    board.row(
                        InlineKeyboardButton("🤖 إعدادات اللعب التلقائي", callback_data="ap_menu")
                    )

                    days_table = "<blockquote>" + "\n".join(table_lines) + "</blockquote>"

                    if played_today:
                        day_status_line = (
                            f"✅ <b>حالة اليوم:</b> تم اللعب اليوم (<code>Day {last_day_idx}</code>)\n"
                            f"⏭ <b>دور الغد:</b> <code>Day {next_day_idx}</code>"
                        )
                    elif last_day_idx and last_date:
                        day_status_line = (
                            f"⏳ <b>حالة اليوم:</b> لم يتم اللعب اليوم\n"
                            f"⭐ <b>دور اليوم:</b> <code>Day {next_day_idx}</code> (آخر لعب: <code>Day {last_day_idx}</code>)"
                        )
                    else:
                        day_status_line = (
                            f"⏳ <b>حالة اليوم:</b> لم يتم اللعب اليوم\n"
                            f"⭐ <b>دور اليوم:</b> <code>Day {next_day_idx}</code>"
                        )

                    ap = get_auto_play_settings()
                    if ap.get("enabled"):
                        ap_mode_short = f"يسأل ➔ {format_time_ar(ap.get('fallback_time', '23:00'))}" if ap.get("ask_before_start", True) else "فوري"
                        auto_status_line = f"🤖 <b>التلقائي:</b> 🟢 <code>{format_time_ar(ap.get('start_time', '15:00'))}</code> ({ap_mode_short})"
                    else:
                        auto_status_line = "🤖 <b>التلقائي:</b> 🔴 متوقف"

                    cache_count = _get_cache_count()
                    header_text = (
                        "🎮 <b>لعبة الأسئلة</b>\n"
                        "━━━━━━━━━━━━━━━\n"
                        f"📊 <b>المفعّل:</b> <code>{total_active}/{total_all}</code>  |  🧠 <b>البنك:</b> <code>{cache_count}</code>\n"
                        f"{day_status_line}\n"
                        f"{auto_status_line}\n\n"
                        f"{days_table}\n"
                        "اختر التشغيل المطلوب 👇"
                    )
                else:
                    board.add(InlineKeyboardButton("❌ لا توجد حسابات أو خطأ بالاتصال", callback_data='ignore'))
                    board.add(InlineKeyboardButton('✍️ تحديد مخصص بالأرقام', callback_data='start_random_custom'))
                    header_text = "❌ تعذر جلب الحسابات من السيرفر."

                board.add(InlineKeyboardButton('🔙 رجوع', callback_data='halan_scripts'))

                bot.edit_message_text(
                    header_text,
                    call.message.chat.id,
                    call.message.message_id,
                    reply_markup=board,
                    parse_mode="HTML"
                )
            except Exception as e:
                try:
                    bot.edit_message_text(
                        f"❌ خطأ أثناء تحميل الحسابات:\n<code>{html.escape(str(e))}</code>",
                        call.message.chat.id,
                        call.message.message_id,
                        parse_mode="HTML"
                    )
                except Exception:
                    pass

        threading.Thread(target=load_and_show).start()

    elif call.data == "start_random_all":
        spec = importlib.util.spec_from_file_location("randomv2", RANDOM_SCRIPT_PATH)
        randomv2 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(randomv2)
        threading.Thread(
            target=randomv2.bot_main_all,
            args=(bot, call.message.chat.id, call.message.message_id)
        ).start()

    elif call.data == "start_random_custom":
        user_states[user_id] = {"step": "ask_custom_day", "action": "random_custom"}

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
                "🎯 <b>لعبة الأسئلة - تحديد مخصص</b>\n"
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
                InlineKeyboardButton("🔙 رجوع", callback_data="random_game")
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

    elif call.data.startswith("start_random_day_"):
        excluded_group = call.data.replace("start_random_day_", "")
        spec = importlib.util.spec_from_file_location("randomv2", RANDOM_SCRIPT_PATH)
        randomv2 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(randomv2)
        threading.Thread(
            target=randomv2.bot_main,
            args=(excluded_group, bot, call.message.chat.id, call.message.message_id)
        ).start()
