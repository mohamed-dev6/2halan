import requests
import time
import json
import os
import random
import uuid
import html
from datetime import datetime
from Halan.utils import SafeMessageTracker

GROQ_API_KEY = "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"

def get_headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "selectedCountry": "",
        "storeVersion": "6.3.65",
        "language": "ar",
        "version": "36400165",
        "device": f"phablet;Redmi;25098RA98G;Android;16;Xiaomi;ar;10800;{random.randint(1000000000, 9999999999)};36400165;{str(uuid.uuid4())}",
        "lat": "30.91496467590332",
        "long": "30.75493049621582",
        "Host": "api.halan.io",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
        "User-Agent": "okhttp/4.12.0",
        "Content-Type": "application/json; charset=UTF-8"
    }

def get_mouled_ai_answer(q_data):
    try:
        q_text = q_data.get('question', 'بدون نص')
        opts = [q_data.get('option1'), q_data.get('option2'), q_data.get('option3'), q_data.get('option4')]
        
        prompt_text = "أنت خبير في الإجابة على الأسئلة العامة. أمامك هذا السؤال والاختيارات. يجب عليك إرجاع النص المطابق للإجابة الصحيحة تماماً من الخيارات، بدون أي زيادات أو شروحات.\n\n"
        prompt_text += f"السؤال: {q_text}\nالخيارات:\n"
        for i, opt in enumerate(opts, 1):
            if opt:
                prompt_text += f"- {opt}\n"
                
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "model": "openai/gpt-oss-20b",
            "messages": [
                {
                    "role": "user",
                    "content": prompt_text,
                }
            ],
            "temperature": 0.5,
        }
        
        url = "https://api.groq.com/openai/v1/chat/completions"
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()

        content = response.json()["choices"][0]["message"]["content"].strip()
        
        # Clean up in case AI added punctuation
        for opt in opts:
            if opt and opt.strip() in content:
                return opt.strip()
                
        # Fallback if no exact match
        return opts[0] if opts[0] else "الشاى"
        
    except Exception as e:
        print(f"AI Error: {e}")
        opts = [q_data.get('option1'), q_data.get('option2'), q_data.get('option3'), q_data.get('option4')]
        return opts[0] if opts[0] else ""

def run_mouled(num, token, idx, total, bot_mode=True, update_callback=None):
    logs = [f"━━━━━━━━━━━━━━━\n📱 <b>[{idx}/{total}]</b> <code>{num}</code>"]
    
    def trigger_update(extra=""):
        if update_callback:
            update_callback("\n".join(logs) + (f"\n{extra}" if extra else ""))

    try:
        h = get_headers(token)

        # 1. Check Status
        status_url = "https://api.halan.io/api/v1/game/mouled/user/status"
        status_res = requests.get(status_url, headers=h, timeout=25)
        status_data = status_res.json()
        
        if status_data.get('data', {}).get('status') != "NO_PRIZE":
            logs.append("⚠️ تم اللعب مسبقاً (أو في وقت استراحة)!")
            trigger_update()
            return "\n".join(logs)

        # We will attempt up to 2 times
        max_attempts = 2
        attempt_logs = []
        
        for attempt in range(1, max_attempts + 1):
            trigger_update(f"⏳ جلب السؤال (محاولة {attempt})...")
            
            # 2. Get Question
            q_url = "https://api.halan.io/api/v1/game/mouled/prize/question/get"
            q_res = requests.get(q_url, headers=h, timeout=25)
            q_data = q_res.json().get('data')
            
            if not q_data:
                logs.append("❌ فشل في جلب السؤال.")
                trigger_update()
                break
                
            question_id = q_data.get('id')
            
            trigger_update("🤖 جاري التفكير في الإجابة (AI)...")
            
            # 3. Get AI Answer
            ai_answer = get_mouled_ai_answer(q_data)
            
            # 4. Check Answer
            check_url = "https://api.halan.io/api/v1/game/mouled/prize/question/answer/check"
            check_payload = {"questionId": question_id, "answer": ai_answer}
            check_res = requests.post(check_url, headers=h, json=check_payload, timeout=25)
            check_data = check_res.json().get('data', {})
            
            is_right = check_data.get('isRightAnswer', False)
            mark = "✅" if is_right else "❌"
            safe_ans = html.escape(str(ai_answer))
            attempt_logs.append(f"💬 إجابة {attempt}: <b>{safe_ans}</b> ({mark})")
            
            if is_right:
                break # Exit loop, proceed to spin

        logs.extend(attempt_logs)
        trigger_update("🎁 جاري لف العجلة لاستلام الجائزة...")
        time.sleep(1)
        
        # 5. Spin
        spin_url = "https://api.halan.io/api/v1/game/mouled/spin"
        spin_res = requests.get(spin_url, headers=h, timeout=25)
        spin_data = spin_res.json().get('data', {})
        prize = spin_data.get('prize', {})
        
        prize_title = prize.get('title', 'جائزة غير معروفة')
        safe_prize = html.escape(str(prize_title))
        logs.append(f"🎁 الجائزة: <b>{safe_prize}</b>")
        trigger_update()
        
    except Exception as e:
        err_s = str(e).lower()
        if "timeout" in err_s:
            short_err = "انتهت مهلة الاتصال بسيرفر حالاً (Timeout)"
        elif "connection" in err_s:
            short_err = "تعذر الاتصال بسيرفر حالاً"
        else:
            short_err = html.escape(str(e)[:120])
        logs.append(f"❌ خطأ: <code>{short_err}</code>")
        trigger_update()
        
    return "\n".join(logs)

def _extract_token(val):
    tok = val.get("acctoken", "") if isinstance(val, dict) else str(val or "")
    return str(tok).strip()

def _filter_active_accounts(accs_dict):
    if not isinstance(accs_dict, dict):
        return {}
    return {num: data for num, data in accs_dict.items() if _extract_token(data)}

def bot_main_all(bot, chat_id, message_id):
    from core.task_manager import try_start_game, finish_game
    stop_ev = try_start_game("mouled_game")
    if stop_ev is None:
        bot.send_message(chat_id, "⚠️ حظك حالا يعمل بالفعل في الخلفية! يمكنك إيقافه من زر الإيقاف أولاً.")
        return
    try:
        from Halan.utils import load_accounts
        accs = _filter_active_accounts(load_accounts(flatten=True))
        if not accs:
            bot.send_message(chat_id, "❌ لا توجد حسابات مفعلة بتوكن للعب!")
            return
            
        nums = list(accs.keys())
        _play_mouled_loop(nums, accs, "الكل", bot, chat_id, message_id, stop_event=stop_ev)
    except Exception as e:
        bot.send_message(chat_id, f"❌ حدث خطأ:\n{e}")
    finally:
        finish_game("mouled_game")

def bot_main_day(excluded_group, bot, chat_id, message_id):
    from core.task_manager import try_start_game, finish_game
    stop_ev = try_start_game("mouled_game")
    if stop_ev is None:
        bot.send_message(chat_id, "⚠️ حظك حالا يعمل بالفعل في الخلفية! يمكنك إيقافه من زر الإيقاف أولاً.")
        return
    try:
        from Halan.utils import load_accounts
        accs = load_accounts(flatten=False)
        if not accs:
            bot.send_message(chat_id, "❌ لا توجد حسابات للعب!")
            return
            
        play_accs = {}
        for g_name, g_accs in accs.items():
            if isinstance(g_accs, dict) and g_name != excluded_group:
                play_accs.update(_filter_active_accounts(g_accs))
                
        if not play_accs:
            bot.send_message(chat_id, "❌ لا توجد حسابات مفعلة بتوكن متبقية بعد الاستبعاد!")
            return
            
        nums = list(play_accs.keys())
        _play_mouled_loop(nums, play_accs, f"باستبعاد {excluded_group}", bot, chat_id, message_id, stop_event=stop_ev)
    except Exception as e:
        bot.send_message(chat_id, f"❌ حدث خطأ:\n{e}")
    finally:
        finish_game("mouled_game")

def bot_main_custom(selected_indexes, bot, chat_id, message_id):
    from core.task_manager import try_start_game, finish_game
    stop_ev = try_start_game("mouled_game")
    if stop_ev is None:
        bot.send_message(chat_id, "⚠️ حظك حالا يعمل بالفعل في الخلفية! يمكنك إيقافه من زر الإيقاف أولاً.")
        return
    try:
        from Halan.utils import load_accounts
        accs = _filter_active_accounts(load_accounts(flatten=True))
        if not accs:
            bot.send_message(chat_id, "❌ لا توجد حسابات مفعلة بتوكن للعب!")
            return
            
        all_nums = list(accs.keys())
        play_accs = {}
        for idx in selected_indexes:
            n_idx = idx - 1
            if 0 <= n_idx < len(all_nums):
                num = all_nums[n_idx]
                play_accs[num] = accs[num]
                
        if not play_accs:
            bot.send_message(chat_id, "❌ لا توجد حسابات صالحة للعب من اختيارك!")
            return
            
        nums = list(play_accs.keys())
        _play_mouled_loop(nums, play_accs, "مخصص", bot, chat_id, message_id, stop_event=stop_ev)
    except Exception as e:
        bot.send_message(chat_id, f"❌ حدث خطأ:\n{e}")
    finally:
        finish_game("mouled_game")

def _play_mouled_loop(nums, accs_dict, mode_name, bot, chat_id, message_id, stop_event=None):
    from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
    from Halan.utils import get_egypt_time_str
    title = (
        "━━━━━━━━━━━━━━━\n"
        f"🎰 <b>حظك حالا ({mode_name})</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"• <b>الحسابات المفعلة:</b> <code>{len(nums)}</code>\n"
        f"• <b>وقت البدء (مصر):</b> <code>{get_egypt_time_str()}</code>\n"
    )
    stop_markup = None
    if stop_event is not None:
        stop_markup = InlineKeyboardMarkup()
        stop_markup.add(InlineKeyboardButton("⏹ إيقاف بعد الحساب الحالي", callback_data="stop_mouled_game"))

    tracker = SafeMessageTracker(
        bot, chat_id, message_id, title,
        max_length=3000, min_interval=1.8, parse_mode="HTML", reply_markup=stop_markup
    )
    tracker.edit(title, force=True)
    
    total = len(nums)
    completed = 0
    stopped_early = False

    for cur, num in enumerate(nums, 1):
        if stop_event is not None and stop_event.is_set():
            stopped_early = True
            break

        tok = accs_dict[num].get("acctoken") if isinstance(accs_dict[num], dict) else accs_dict[num]
        if not tok:
            continue
            
        def update_cb(current_log):
            tracker.update_progress(current_log)

        res = run_mouled(num, tok, cur, total, bot_mode=True, update_callback=update_cb)
        tracker.append_result(res)
        completed += 1

        if stop_event is not None and stop_event.is_set():
            if cur != total:
                stopped_early = True
            break
        
        if cur != total:
            try:
                from core.contorl_data import get_mouled_delay
                min_wt, max_wt = get_mouled_delay()
            except Exception:
                min_wt, max_wt = 100, 156
            wt = random.randint(min_wt, max_wt) if min_wt < max_wt else min_wt
            for rem in range(wt, 0, -5):
                if stop_event is not None and stop_event.is_set():
                    stopped_early = True
                    break
                tracker.show_countdown(rem)
                if stop_event is not None:
                    if stop_event.wait(timeout=min(5, rem)):
                        stopped_early = True
                        break
                else:
                    time.sleep(min(5, rem))
            if stopped_early:
                break

    if stopped_early:
        tracker.finish(f"━━━━━━━━━━━━━━━\n⏹ <b>تم إيقاف حظك حالا بعد إتمام {completed}/{total} حساب.</b>\n━━━━━━━━━━━━━━━")
        return

    tracker.finish("━━━━━━━━━━━━━━━\n🎉 <b>انتهى اللعب بنجاح!</b>\n━━━━━━━━━━━━━━━")

