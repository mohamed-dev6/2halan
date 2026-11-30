import html
import threading
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from core.config import bot, ADMIN_ID, user_states
from Halan.utils import load_accounts, send_accounts_action
import core.messages as msg

# كاش بسيط لأسماء الجروبات لربط الفهرس (g_idx) باسم الجروب لتجنب حد 64 بايت في callback_data
_GROUPS_LIST_CACHE = []


def _fetch_groups_data():
    global _GROUPS_LIST_CACHE
    data = load_accounts(flatten=False)
    if isinstance(data, dict) and data:
        _GROUPS_LIST_CACHE = [k for k, v in data.items() if isinstance(v, dict)]
    return data if isinstance(data, dict) else {}


def _get_group_name(g_idx: int, data: dict = None) -> str:
    global _GROUPS_LIST_CACHE
    if data and isinstance(data, dict):
        keys = [k for k, v in data.items() if isinstance(v, dict)]
        if keys:
            _GROUPS_LIST_CACHE = keys
    if 0 <= g_idx < len(_GROUPS_LIST_CACHE):
        return _GROUPS_LIST_CACHE[g_idx]
    return f"Group {g_idx + 1}"


def render_groups_menu(chat_id, message_id):
    data = _fetch_groups_data()
    board = InlineKeyboardMarkup(row_width=1)

    if not data:
        board.add(InlineKeyboardButton("🔄 إعادة المحاولة", callback_data="am_main"))
        board.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home"))
        try:
            bot.edit_message_text(
                "❌ تعذر جلب الحسابات من السيرفر حالياً.",
                chat_id,
                message_id,
                reply_markup=board
            )
        except Exception:
            pass
        return

    total_all = 0
    active_all = 0

    for idx, g_name in enumerate(_GROUPS_LIST_CACHE):
        g_accs = data.get(g_name, {})
        if not isinstance(g_accs, dict):
            continue
        g_total = len(g_accs)
        g_active = sum(
            1 for v in g_accs.values()
            if (isinstance(v, dict) and str(v.get("acctoken", "")).strip())
            or (isinstance(v, str) and v.strip())
        )
        total_all += g_total
        active_all += g_active
        btn_label = f"📁 {g_name}  (🟢 {g_active}/{g_total})"
        board.add(InlineKeyboardButton(btn_label, callback_data=f"am_grp:{idx}"))

    board.add(InlineKeyboardButton("🔍 بحث عن رقم", callback_data="am_search"))
    board.row(
        InlineKeyboardButton("🔄 تحديث", callback_data="am_main"),
        InlineKeyboardButton("🔙 رجوع", callback_data="back_home")
    )

    text = (
        "━━━━━━━━━━━━━━━\n"
        "🗂 <b>إدارة الحسابات والتوكنات</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"• إجمالي الحسابات: <b>{total_all}</b>\n"
        f"• مفعل بتوكن (🟢): <b>{active_all}</b>\n"
        f"• بدون توكن (🔴): <b>{total_all - active_all}</b>\n"
        "━━━━━━━━━━━━━━━\n"
        "اختر الجروب لعرض وتعديل الأرقام 👇"
    )

    try:
        bot.edit_message_text(text, chat_id, message_id, reply_markup=board, parse_mode="HTML")
    except Exception:
        pass


def render_group_numbers(chat_id, message_id, g_idx: int, data: dict = None):
    if data is None:
        data = _fetch_groups_data()

    g_name = _get_group_name(g_idx, data)
    g_accs = data.get(g_name, {}) if isinstance(data, dict) else {}

    board = InlineKeyboardMarkup(row_width=2)
    buttons = []
    active_count = 0

    if isinstance(g_accs, dict):
        for num, info in g_accs.items():
            tok = info.get("acctoken", "") if isinstance(info, dict) else str(info or "")
            has_tok = bool(str(tok).strip())
            if has_tok:
                active_count += 1
            icon = "🟢" if has_tok else "🔴"
            buttons.append(
                InlineKeyboardButton(f"{icon} {num}", callback_data=f"am_num:{g_idx}:{num}")
            )

    if buttons:
        board.add(*buttons)

    board.row(InlineKeyboardButton("➕ إضافة رقم للجروب", callback_data=f"am_add:{g_idx}"))
    board.row(InlineKeyboardButton("🔙 رجوع للجروبات", callback_data="am_main"))

    total_count = len(g_accs) if isinstance(g_accs, dict) else 0
    text = (
        "━━━━━━━━━━━━━━━\n"
        f"📁 <b>{html.escape(g_name)}</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"• العدد الكلي: <b>{total_count}</b>  |  🟢 شغال: <b>{active_count}</b>  |  🔴 فاضي: <b>{total_count - active_count}</b>\n"
        "━━━━━━━━━━━━━━━\n"
        "اضغط على الرقم لتعديل أو تفريغ التوكن أو حذفه 👇"
    )

    try:
        bot.edit_message_text(text, chat_id, message_id, reply_markup=board, parse_mode="HTML")
    except Exception:
        pass


def render_number_details(chat_id, message_id, g_idx: int, number: str, data: dict = None):
    if data is None:
        data = _fetch_groups_data()

    g_name = _get_group_name(g_idx, data)
    g_accs = data.get(g_name, {}) if isinstance(data, dict) else {}

    if not isinstance(g_accs, dict) or number not in g_accs:
        render_group_numbers(chat_id, message_id, g_idx, data)
        return

    info = g_accs[number]
    tok = info.get("acctoken", "") if isinstance(info, dict) else str(info or "")
    tok = str(tok).strip()

    status_str = "🟢 موجود" if tok else "🔴 فارغ"
    tok_preview = (
        f"\n<b>التوكن الحالي:</b>\n<blockquote expandable><code>{html.escape(tok)}</code></blockquote>"
        if tok else ""
    )

    text = (
        "━━━━━━━━━━━━━━━\n"
        f"📱 <b>الرقم:</b> <code>{html.escape(number)}</code>\n"
        f"📁 <b>الجروب:</b> {html.escape(g_name)}\n"
        f"🔑 <b>حالة التوكن:</b> {status_str}"
        f"{tok_preview}\n"
        "━━━━━━━━━━━━━━━\n"
        "اختر الإجراء المطلوب 👇"
    )

    board = InlineKeyboardMarkup(row_width=1)
    board.add(
        InlineKeyboardButton("🔑 وضع / تعديل التوكن", callback_data=f"am_set:{g_idx}:{number}"),
        InlineKeyboardButton("🧹 تفريغ التوكن", callback_data=f"am_clr:{g_idx}:{number}"),
        InlineKeyboardButton("🗑 حذف الرقم", callback_data=f"am_del:{g_idx}:{number}"),
        InlineKeyboardButton("🔙 رجوع للجروب", callback_data=f"am_grp:{g_idx}")
    )

    try:
        bot.edit_message_text(text, chat_id, message_id, reply_markup=board, parse_mode="HTML")
    except Exception:
        pass


@bot.callback_query_handler(func=lambda call: call.data in ("am_main", "am_search") or call.data.startswith(("am_grp:", "am_num:", "am_set:", "am_clr:", "am_del:", "am_add:")))
def accounts_manager_callback(call):
    user_id = call.from_user.id
    if user_id != ADMIN_ID:
        bot.answer_callback_query(call.id, msg.ADMIN_COMMAND_ONLY, show_alert=True)
        return

    chat_id = call.message.chat.id
    message_id = call.message.message_id
    data_str = call.data

    # تنظيف أي حالة إدخال سابقة خاصة بإدارة الحسابات
    if user_id in user_states and str(user_states[user_id].get("action", "")).startswith("am_"):
        del user_states[user_id]

    if data_str == "am_main":
        bot.answer_callback_query(call.id, "⏳ جاري تحميل الجروبات...")
        threading.Thread(target=render_groups_menu, args=(chat_id, message_id)).start()
        return

    if data_str == "am_search":
        user_states[user_id] = {
            "action": "am_search_number",
            "message_id": message_id
        }
        cancel_board = InlineKeyboardMarkup().add(
            InlineKeyboardButton("🔙 رجوع للجروبات", callback_data="am_main")
        )
        prompt_text = (
            "━━━━━━━━━━━━━━━\n"
            "🔍 <b>بحث عن رقم في الجروبات</b>\n"
            "━━━━━━━━━━━━━━━\n"
            "✍️ أرسل الرقم الذي تريد البحث عنه الآن:\n"
            "• رقم واحد: <code>01012345678</code>\n"
            "• أو أكثر من رقم تحت بعض\n"
            "<i>(اضغط رجوع للإلغاء)</i>"
        )
        bot.answer_callback_query(call.id)
        try:
            bot.edit_message_text(prompt_text, chat_id, message_id, reply_markup=cancel_board, parse_mode="HTML")
        except Exception:
            pass
        return

    if data_str.startswith("am_grp:"):
        g_idx = int(data_str.split(":")[1])
        bot.answer_callback_query(call.id)
        threading.Thread(target=render_group_numbers, args=(chat_id, message_id, g_idx)).start()
        return

    if data_str.startswith("am_num:"):
        _, g_idx_s, number = data_str.split(":", 2)
        g_idx = int(g_idx_s)
        bot.answer_callback_query(call.id)
        threading.Thread(target=render_number_details, args=(chat_id, message_id, g_idx, number)).start()
        return

    if data_str.startswith("am_set:"):
        _, g_idx_s, number = data_str.split(":", 2)
        g_idx = int(g_idx_s)
        g_name = _get_group_name(g_idx)

        user_states[user_id] = {
            "action": "am_set_token",
            "g_idx": g_idx,
            "group": g_name,
            "number": number,
            "message_id": message_id
        }

        cancel_board = InlineKeyboardMarkup().add(
            InlineKeyboardButton("🔙 رجوع / إلغاء", callback_data=f"am_num:{g_idx}:{number}")
        )
        prompt_text = (
            "━━━━━━━━━━━━━━━\n"
            f"🔑 <b>تحديث توكن الرقم:</b> <code>{html.escape(number)}</code>\n"
            f"📁 <b>الجروب:</b> {html.escape(g_name)}\n"
            "━━━━━━━━━━━━━━━\n"
            "✍️ أرسل التوكن الجديد الآن في رسالة 👇\n"
            "<i>(أو اضغط رجوع للإلغاء)</i>"
        )
        bot.answer_callback_query(call.id)
        try:
            bot.edit_message_text(prompt_text, chat_id, message_id, reply_markup=cancel_board, parse_mode="HTML")
        except Exception:
            pass
        return

    if data_str.startswith("am_clr:"):
        _, g_idx_s, number = data_str.split(":", 2)
        g_idx = int(g_idx_s)
        g_name = _get_group_name(g_idx)

        def _do_clear():
            res = send_accounts_action({
                "action": "update_token",
                "group": g_name,
                "number": number,
                "token": ""
            })
            if res.get("status"):
                bot.answer_callback_query(call.id, "✅ تم تفريغ التوكن بنجاح!", show_alert=False)
                render_number_details(chat_id, message_id, g_idx, number)
            else:
                bot.answer_callback_query(call.id, f"❌ {res.get('message', 'فشل التحديث')}", show_alert=True)

        threading.Thread(target=_do_clear).start()
        return

    if data_str.startswith("am_del:"):
        _, g_idx_s, number = data_str.split(":", 2)
        g_idx = int(g_idx_s)
        g_name = _get_group_name(g_idx)

        def _do_delete():
            res = send_accounts_action({
                "action": "delete_account",
                "group": g_name,
                "number": number
            })
            if res.get("status"):
                bot.answer_callback_query(call.id, f"🗑 تم حذف الرقم {number} بنجاح!", show_alert=False)
                render_group_numbers(chat_id, message_id, g_idx)
            else:
                bot.answer_callback_query(call.id, f"❌ {res.get('message', 'فشل الحذف')}", show_alert=True)

        threading.Thread(target=_do_delete).start()
        return

    if data_str.startswith("am_add:"):
        g_idx = int(data_str.split(":")[1])
        g_name = _get_group_name(g_idx)

        user_states[user_id] = {
            "action": "am_add_account",
            "g_idx": g_idx,
            "group": g_name,
            "message_id": message_id
        }

        cancel_board = InlineKeyboardMarkup().add(
            InlineKeyboardButton("🔙 رجوع / إلغاء", callback_data=f"am_grp:{g_idx}")
        )
        prompt_text = (
            "━━━━━━━━━━━━━━━\n"
            f"➕ <b>إضافة رقم جديد إلى {html.escape(g_name)}</b>\n"
            "━━━━━━━━━━━━━━━\n"
            "✍️ أرسل الرقم الآن في رسالة:\n"
            "• لإضافة رقم بدون توكن أرسل الرقم فقط:\n"
            "<code>01012345678</code>\n\n"
            "• أو أرسل الرقم وبعده مسافة ثم التوكن:\n"
            "<code>01012345678 eyJhbG...</code>"
        )
        bot.answer_callback_query(call.id)
        try:
            bot.edit_message_text(prompt_text, chat_id, message_id, reply_markup=cancel_board, parse_mode="HTML")
        except Exception:
            pass
        return

