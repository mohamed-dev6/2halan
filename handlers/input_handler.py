import asyncio
import time
from core.config import bot, user_states
from core.utils import notify_admin
from core.keyboards import keyboard_main
import core.messages as msg

@bot.message_handler(func=lambda message: message.text and not message.text.startswith('/'))
def handle_credentials(message):
    notify_admin(message.from_user, message.text)
    user_id = message.from_user.id

    if user_id in user_states:
        state = user_states[user_id]

        if state.get("action") == "ap_custom_time":
            from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
            from core.contorl_data import parse_flexible_time
            from handlers.random_game import _apply_auto_time_change

            field = state.get("field", "start_time")
            parsed = parse_flexible_time(message.text)
            if not parsed:
                bot.reply_to(
                    message,
                    "❌ صيغة وقت غير صحيحة! أرسل الوقت مثل <code>15:30</code> أو <code>3:30 م</code> أو <code>11 م</code>.",
                    parse_mode="HTML",
                )
                return

            ok, reply_msg = _apply_auto_time_change(field, parsed)
            if not ok:
                bot.reply_to(message, reply_msg)
                return

            user_states.pop(user_id, None)
            back_board = InlineKeyboardMarkup().add(
                InlineKeyboardButton("🤖 العودة لإعدادات التلقائي", callback_data="ap_menu")
            )
            bot.reply_to(message, f"<b>{reply_msg}</b>", reply_markup=back_board, parse_mode="HTML")
            return

        if state.get("action") == "multi_step_input":
            from handlers.inputs import _cancel_markup
            prompts = state.get("prompts", [])
            step = state.get("step", 0)
            collected = state.get("collected_inputs", [])
            target_func = state.get("target_func")
            cancel_cb = state.get("cancel_callback", "balance_menu")

            collected.append(message.text.strip())
            next_step = step + 1

            if next_step < len(prompts):
                state["step"] = next_step
                state["collected_inputs"] = collected
                bot.send_message(
                    message.chat.id,
                    prompts[next_step],
                    reply_markup=_cancel_markup(cancel_cb),
                    parse_mode="HTML",
                )
            else:
                user_states.pop(user_id, None)
                if callable(target_func):
                    target_func(message.chat.id, collected)
            return

        if state.get("action") == "random_custom" and state.get("step") == "ask_custom_day":
            import importlib.util
            import threading
            raw_input = message.text.strip()
            
            chosen = []
            try:
                for part in raw_input.split():
                    if "-" in part:
                        a, b = map(int, part.split("-"))
                        chosen.extend(range(min(a,b), max(a,b)+1))
                    else:
                        chosen.append(int(part))
                sel = list(dict.fromkeys(chosen))
            except:
                bot.reply_to(message, "❌ تنسيق غير صحيح! يرجى إدخال أرقام فقط مثل: 1 2 3 أو 1-5")
                return
                
            if not sel:
                bot.reply_to(message, "❌ لم يتم اختيار أي أرقام!")
                return
                
            import os
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            spec = importlib.util.spec_from_file_location("randomv2", os.path.join(base_dir, "Halan", "randomv2.0.py"))
            randomv2 = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(randomv2)
            
            m = bot.reply_to(message, f"⏳ جاري بدء اللعب المخصص لـ {len(sel)} حساب...")
            threading.Thread(target=randomv2.bot_main_custom, args=(sel, bot, message.chat.id, m.message_id)).start()
            
            del user_states[user_id]
            return

        elif state.get("action") == "mouled_custom" and state.get("step") == "ask_mouled_custom":
            import importlib.util
            import threading
            raw_input = message.text.strip()
            
            chosen = []
            try:
                for part in raw_input.split():
                    if "-" in part:
                        a, b = map(int, part.split("-"))
                        chosen.extend(range(min(a,b), max(a,b)+1))
                    else:
                        chosen.append(int(part))
                sel = list(dict.fromkeys(chosen))
            except:
                bot.reply_to(message, "❌ تنسيق غير صحيح! يرجى إدخال أرقام فقط مثل: 1 2 3 أو 1-5")
                return
                
            if not sel:
                bot.reply_to(message, "❌ لم يتم اختيار أي أرقام!")
                return
                
            import os
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            spec = importlib.util.spec_from_file_location("mouled", os.path.join(base_dir, "Halan", "mouled.py"))
            mouled = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mouled)
            
            m = bot.reply_to(message, f"⏳ جاري بدء حظك حالا (المخصص) لـ {len(sel)} حساب...")
            threading.Thread(target=mouled.bot_main_custom, args=(sel, bot, message.chat.id, m.message_id)).start()
            
            del user_states[user_id]
            return

        elif state.get("action") == "custom_delay":
            target = state.get("target", "both")
            raw_input = message.text.strip()
            
            parts = raw_input.split()
            try:
                nums = [int(p) for p in parts]
                if not nums or any(n <= 0 for n in nums):
                    raise ValueError
                if len(nums) == 1:
                    min_sec = max_sec = nums[0]
                else:
                    min_sec = min(nums[0], nums[1])
                    max_sec = max(nums[0], nums[1])
            except:
                bot.reply_to(message, "❌ إدخال غير صحيح! يرجى إرسال أرقام صحيحة أكبر من الصفر بالثواني (مثال: 45 أو 60 120)")
                return

            from core.contorl_data import set_delays_db
            set_delays_db(target, min_sec, max_sec)
            del user_states[user_id]
            
            w_text = f"{min_sec} ثانية" if min_sec == max_sec else f"من {min_sec} إلى {max_sec} ثانية"
            from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
            back_btn = InlineKeyboardMarkup().add(
                InlineKeyboardButton('⏱️ العودة لإعدادات الانتظار', callback_data='delay_settings')
            )
            bot.reply_to(
                message,
                f"✅ <b>تم ضبط وقت الانتظار بنجاح!</b>\n\n⏱️ الوقت الجديد: <b>{w_text}</b>",
                reply_markup=back_btn,
                parse_mode="HTML"
            )
            return

        elif state.get("action") == "am_set_token":
            import html
            from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
            from Halan.utils import send_accounts_action

            g_idx = state.get("g_idx", 0)
            group = state.get("group", "")
            number = state.get("number", "")
            new_token = message.text.strip()
            if new_token.lower().startswith("bearer "):
                new_token = new_token[7:].strip()

            del user_states[user_id]

            res = send_accounts_action({
                "action": "update_token",
                "group": group,
                "number": number,
                "token": new_token
            })

            board = InlineKeyboardMarkup(row_width=1)
            board.add(
                InlineKeyboardButton(f"📱 العودة للرقم ({number})", callback_data=f"am_num:{g_idx}:{number}"),
                InlineKeyboardButton(f"📁 العودة لـ {group}", callback_data=f"am_grp:{g_idx}")
            )

            if res.get("status"):
                bot.reply_to(
                    message,
                    f"✅ <b>تم تحديث التوكن بنجاح!</b>\n📱 الرقم: <code>{html.escape(number)}</code>\n📁 الجروب: <b>{html.escape(group)}</b>",
                    reply_markup=board,
                    parse_mode="HTML"
                )
            else:
                err_msg = html.escape(str(res.get("message", "فشل التحديث")))
                bot.reply_to(
                    message,
                    f"❌ <b>فشل تحديث التوكن:</b>\n<code>{err_msg}</code>",
                    reply_markup=board,
                    parse_mode="HTML"
                )
            return

        elif state.get("action") == "am_add_account":
            import html
            from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
            from Halan.utils import send_accounts_action

            g_idx = state.get("g_idx", 0)
            group = state.get("group", "")
            raw_text = message.text.strip()

            parts = raw_text.split(maxsplit=1)
            number = parts[0].strip() if parts else ""
            token = parts[1].strip() if len(parts) > 1 else ""
            if token.lower().startswith("bearer "):
                token = token[7:].strip()

            if not number.isdigit():
                bot.reply_to(message, "❌ يرجى إرسال رقم هاتف صحيح (أرقام فقط)، أو الرقم متبوعاً بمسافة ثم التوكن.")
                return

            del user_states[user_id]

            res = send_accounts_action({
                "action": "add_account",
                "group": group,
                "number": number,
                "token": token
            })

            board = InlineKeyboardMarkup(row_width=1)
            board.add(
                InlineKeyboardButton(f"📁 العودة لـ {group}", callback_data=f"am_grp:{g_idx}"),
                InlineKeyboardButton("🗂 كل الجروبات", callback_data="am_main")
            )

            if res.get("status"):
                tok_state = "🟢 مضاف مع التوكن" if token else "🔴 بدون توكن (فارغ)"
                bot.reply_to(
                    message,
                    f"✅ <b>تمت إضافة الرقم بنجاح!</b>\n📱 الرقم: <code>{html.escape(number)}</code>\n📁 الجروب: <b>{html.escape(group)}</b>\n🔑 الحالة: {tok_state}",
                    reply_markup=board,
                    parse_mode="HTML"
                )
            else:
                err_msg = html.escape(str(res.get("message", "فشل الإضافة")))
                bot.reply_to(
                    message,
                    f"❌ <b>فشل إضافة الرقم:</b>\n<code>{err_msg}</code>",
                    reply_markup=board,
                    parse_mode="HTML"
                )
            return

        elif state.get("action") == "am_search_number":
            import html
            import re
            import threading
            from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
            from handlers.accounts_manager import _fetch_groups_data

            raw_nums = re.findall(r"\d+", message.text)
            search_nums = []
            seen = set()
            for n in raw_nums:
                if n.startswith("20") and len(n) == 12:
                    n = "0" + n[2:]
                if n not in seen:
                    seen.add(n)
                    search_nums.append(n)

            if not search_nums:
                bot.reply_to(message, "❌ يرجى إرسال رقم هاتف صحيح للبحث.")
                return

            del user_states[user_id]
            wait_msg = bot.reply_to(message, "⏳ <b>جاري البحث في الجروبات...</b>", parse_mode="HTML")

            def _do_search():
                data = _fetch_groups_data()
                board = InlineKeyboardMarkup(row_width=1)

                if not data:
                    board.add(
                        InlineKeyboardButton("🔍 بحث تاني", callback_data="am_search"),
                        InlineKeyboardButton("🔙 رجوع للجروبات", callback_data="am_main")
                    )
                    bot.edit_message_text(
                        "❌ تعذر جلب الحسابات من السيرفر حالياً.",
                        wait_msg.chat.id,
                        wait_msg.message_id,
                        reply_markup=board
                    )
                    return

                found_map = {}
                valid_groups = [(k, v) for k, v in data.items() if isinstance(v, dict)]
                for g_idx, (g_name, g_accs) in enumerate(valid_groups):
                    g_total = len(g_accs)
                    for pos, (num_key, info) in enumerate(g_accs.items(), 1):
                        tok = info.get("acctoken", "") if isinstance(info, dict) else str(info or "")
                        has_tok = bool(str(tok).strip())
                        found_map[str(num_key).strip()] = (g_idx, g_name, pos, g_total, has_tok)

                if len(search_nums) == 1:
                    q_num = search_nums[0]
                    if q_num in found_map:
                        g_idx, g_name, pos, g_total, has_tok = found_map[q_num]
                        tok_str = "🟢 موجود" if has_tok else "🔴 بدون توكن"
                        text = (
                            "━━━━━━━━━━━━━━━\n"
                            f"✅ <b>الرقم موجود:</b> <code>{html.escape(q_num)}</code>\n"
                            f"📁 <b>الجروب:</b> <b>{html.escape(g_name)}</b> (الجروب رقم {g_idx + 1})\n"
                            f"🔢 <b>ترتيبه في الجروب:</b> رقم <b>{pos}</b> (من أصل {g_total})\n"
                            f"🔑 <b>التوكن:</b> {tok_str}\n"
                            "━━━━━━━━━━━━━━━"
                        )
                        board.add(
                            InlineKeyboardButton("📱 فتح تفاصيل الرقم", callback_data=f"am_num:{g_idx}:{q_num}"),
                            InlineKeyboardButton("🔍 بحث عن رقم تاني", callback_data="am_search"),
                            InlineKeyboardButton("🔙 رجوع للجروبات", callback_data="am_main")
                        )
                    else:
                        text = (
                            "━━━━━━━━━━━━━━━\n"
                            f"❌ <b>الرقم غير موجود في أي جروب:</b>\n"
                            f"<code>{html.escape(q_num)}</code>\n"
                            "━━━━━━━━━━━━━━━"
                        )
                        board.add(
                            InlineKeyboardButton("🔍 بحث عن رقم تاني", callback_data="am_search"),
                            InlineKeyboardButton("🔙 رجوع للجروبات", callback_data="am_main")
                        )
                else:
                    found_count = 0
                    lines = []
                    for q_num in search_nums:
                        if q_num in found_map:
                            found_count += 1
                            g_idx, g_name, pos, g_total, has_tok = found_map[q_num]
                            tok_icon = "🟢" if has_tok else "🔴"
                            lines.append(
                                f"✅ <code>{html.escape(q_num)}</code> — <b>{html.escape(g_name)}</b> (رقم {pos}/{g_total}) {tok_icon}"
                            )
                        else:
                            lines.append(f"❌ <code>{html.escape(q_num)}</code> — غير موجود")

                    not_found_count = len(search_nums) - found_count
                    header = (
                        "━━━━━━━━━━━━━━━\n"
                        f"🔍 <b>نتائج البحث ({len(search_nums)} رقم)</b>\n"
                        f"✅ موجود: <b>{found_count}</b>  |  ❌ غير موجود: <b>{not_found_count}</b>\n"
                        "━━━━━━━━━━━━━━━\n"
                    )
                    body = "\n".join(lines)
                    text = header + body
                    if len(text) > 3900:
                        text = text[:3850] + "\n...\n⚠️ تم اختصار باقي القائمة لطول الرسالة."
                    board.add(
                        InlineKeyboardButton("🔍 بحث تاني", callback_data="am_search"),
                        InlineKeyboardButton("🔙 رجوع للجروبات", callback_data="am_main")
                    )

                try:
                    bot.edit_message_text(
                        text,
                        wait_msg.chat.id,
                        wait_msg.message_id,
                        reply_markup=board,
                        parse_mode="HTML"
                    )
                except Exception:
                    pass

            threading.Thread(target=_do_search).start()
            return

@bot.message_handler(commands=['cancel'])
def cancel_command_handler(message):
    user_id = message.from_user.id
    if user_id in user_states:
        del user_states[user_id]
        bot.reply_to(message, "❌ تم إلغاء العملية بنجاح.")
    else:
        bot.reply_to(message, "لا توجد عملية جارية لإلغائها.")
