import requests
import time
import json
import os
import random
import threading
import uuid
import sys
from datetime import datetime

QUESTIONS_CACHE_FILE = os.path.join(os.path.dirname(__file__), "questions_cache.json")
_CACHE_LOCK = threading.Lock()
_UNKNOWN_SCORE_SCHEMA_LOGGED = False


def load_question_cache():
    with _CACHE_LOCK:
        if not os.path.exists(QUESTIONS_CACHE_FILE):
            return {}
        try:
            with open(QUESTIONS_CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}


def save_question_cache(cache):
    with _CACHE_LOCK:
        try:
            with open(QUESTIONS_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(cache, f, ensure_ascii=False, indent=2)
        except Exception:
            pass


def sync_question_cache_from_server():
    """سحب بنك الأسئلة من الـ PHP ودمجه مع النسخة المحلية قبل بدء الجولة."""
    local_cache = load_question_cache()
    try:
        from Halan.utils import fetch_questions_bank, sync_questions_bank_action
        remote_cache = fetch_questions_bank()
        if isinstance(remote_cache, dict):
            missing_on_remote = {
                qid: entry for qid, entry in local_cache.items()
                if qid not in remote_cache
            }
            merged = {**local_cache, **remote_cache}
            save_question_cache(merged)
            if missing_on_remote:
                sync_questions_bank_action({"action": "upsert", "items": missing_on_remote})
            return merged
    except Exception as e:
        print(f"[Cache Sync] تعذر المزامنة مع الـ PHP (سيتم العمل بالنسخة المحلية): {e}")
    return local_cache


def _check_is_right_answer(resp_json):
    """Read data.isRightAnswer directly from puzzle/score/update response."""
    if not isinstance(resp_json, dict):
        return None
    data = resp_json.get("data")
    if isinstance(data, dict) and isinstance(data.get("isRightAnswer"), bool):
        return data["isRightAnswer"]
    if isinstance(resp_json.get("isRightAnswer"), bool):
        return resp_json["isRightAnswer"]
    return None


# ════════════════════════════════════════════════════════
#  🎯 Functions
# ════════════════════════════════════════════════════════

def line(char="═", l=50):
    return char * l

def ok(msg):
    print(f"✓ {msg}")

def err(msg):
    print(f"✗ {msg}")

def info(msg):
    print(f"→ {msg}")

def box(title):
    print(f"\n{line('┈', 50)}")
    print(f"┃ {title}")
    print(f"{line('┈', 50)}")

# ════════════════════════════════════════════════════════
#  📱 Main
# ════════════════════════════════════════════════════════

FILE = os.path.join(os.path.dirname(__file__), "accountsV2.json")

def load():
    accounts = load_accounts()
    if not accounts:
        err("Accounts file not found or empty!")
        return None
    ok(f"Loaded {len(accounts)} accounts")
    time.sleep(0.3)
    return accounts

def show(nums):
    print(f"Total: {len(nums)}\n")
    for i, n in enumerate(nums, 1):
        print(f"[{i:02d}] {n}")
        if i % 5 == 0 and i < len(nums):
            print()

# NEW FUNCTION (DAY SYSTEM & CUSTOM SELECTION)
def get_day_selection():
    days = {
        "1": ("Day 1", (6, 25)),
        "2": ("Day 2", (1, 5, 11, 25)),
        "3": ("Day 3", (1, 10, 16, 25)),
        "4": ("Day 4", (1, 15, 21, 25)),
        "5": ("Day 5", (1, 20))
    }

    print('━'*50)
    print("1 = Day 1 [6] → [25] ")
    print("2 = Day 2 [1] → [5] [11] → [25]")
    print("3 = Day 3 [1] → [10] [16] → [25]")
    print("4 = Day 4 [1] → [15] [21] → [25]")
    print("5 = Day 5 [1] → [20]")
    print("\nOr Custom Selection:")
    print("Ex: 1 2 3  or  1-5")
    print('━'*50)

    d = input("▶️ Enter: ").strip()

    sel = []
    if d in days:
        name, parts = days[d]
        if len(parts) == 2:
            a, b = parts
            sel = list(range(a, b+1))
            print(f"\n{name} will select accounts from {a} to {b}")
        else:
            a, b, c, d2 = parts
            sel = list(range(a, b+1)) + list(range(c, d2+1))
            print(f"\n{name} will select accounts from {a} to {b} and from {c} to {d2}")
    else:
        try:
            parts = d.split()
            for p in parts:
                if '-' in p:
                    start, end = map(int, p.split('-'))
                    if start > end:
                        start, end = end, start
                    sel.extend(range(start, end+1))
                else:
                    sel.append(int(p))
            
            sel = sorted(list(set(sel)))
            print(f"\nWill select custom accounts: {sel}")
        except Exception as e:
            err("Invalid input format!")
            sys.exit()

    input("Press ENTER to confirm...")

    return sel

from Halan.utils import get_headers, load_accounts
GROQ_API_KEY = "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"

def get_ai_answers(qs):
    prompt_text = """أنت خبير تدقيق حقائق ومسابقات. مهمتك استخراج الإجابة الصحيحة فقط لكل سؤال بعد التحقق منها بأعلى درجة ممكنة من الدقة.

## قواعد العمل

1. اقرأ السؤال وجميع الاختيارات بدقة وافهم المقصود الحقيقي قبل اختيار أي إجابة.
2. تحقق من الإجابة باستخدام المعرفة الموثوقة والمنطق، وإذا احتاج السؤال معلومات خارجية فتحقق منها أولًا.
3. لا تعتمد على التخمين أو الأكثر شيوعًا أو الانطباع الأول.
4. استبعد جميع الاختيارات الخاطئة ثم راجع الإجابة مرة أخرى وكأن مراجعًا مستقلًا يحاول إثبات أنها خاطئة، ولا تعتمدها إلا إذا اجتازت المراجعة.
5. إذا كان السؤال يعتمد على صورة:
   - حلل الصورة نفسها.
   - حلل اسم الصورة والرابط إن وجد.
   - استخرج أي نصوص أو شعارات أو معالم ظاهرة.
   - حدد المعلم أو الشيء أولًا ثم اختر الإجابة الصحيحة.
6. إذا كان السؤال يحتوي على خطأ، أو كانت الاختيارات غير صحيحة، أو لم تصل إلى درجة يقين مرتفعة، فاكتب "1" بدلًا من التخمين.
7. لا تعرض طريقة التفكير أو المراجعة الداخلية.
8. لا تكتب أي شرح أو تعليق أو ملاحظات.

## تنسيق الإخراج (إلزامي)

يجب أن يكون الرد بالكامل عبارة عن JSON صالح ومنسق (Pretty JSON)، وليس JSON في سطر واحد.

- اكتب كل QuestionID في سطر مستقل.
- ضع مسافة بادئة (Indentation) كما في المثال.
- لا تكتب أي نص قبل JSON أو بعده.
- لا تكتب ```json أو أي Markdown.
- لا تكتب كلمة JSON أو أي تعليق.

إذا لم تكن متأكدًا من الإجابة بدرجة يقين مرتفعة، أو كانت الخيارات خاطئة، أو لم تتمكن من التحقق من الإجابة، فاكتب:

"مفيش اجابة"

بدلًا من رقم الاختيار.

المثال التالي لتوضيح شكل التنسيق فقط، وليس للإجابة أو النسخ:

{
  "17876": 1,
  "12636": 2,
  "28298": "1",#اكتب 1 لو مفيش اجابة صحيحه
  "17864": 4,
  "26004": 3
}

⚠️ مهم جدًا:
- لا تنسخ أرقام المثال.
- لا تنسخ الإجابات الموجودة في المثال.
- أنشئ JSON جديدًا اعتمادًا على الأسئلة الحالية فقط.
- يجب أن يحتوي الرد على نفس عدد الأسئلة المرسلة فقط.
- إذا لم توجد أسئلة فلا تُخرج المثال.

الأسئلة:

"""
    for q in qs:
        qid = q.get('id')
        q_text = q.get('name') or q.get('question') or q.get('title') or q.get('text') or 'بدون نص'
        prompt_text += f"📌 Question ID: {qid}\n"
        prompt_text += f"📝 Question: {q_text}\n"
        opts = [q.get('option1'), q.get('option2'), q.get('option3'), q.get('option4')]
        for i, opt in enumerate(opts, 1):
            if opt:
                prompt_text += f"{i}. {opt}\n"
        prompt_text += "\n"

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
        "temperature": 0.7,
    }
    
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()

        content = response.json()["choices"][0]["message"]["content"].strip()
        
        # Print the AI's response to the terminal
        print(f"\n🤖 AI Response:\n{content}\n")
        
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        ai_answers = json.loads(content)
        return {str(k): int(v) for k, v in ai_answers.items() if str(v).isdigit()}
    except requests.exceptions.RequestException as e:
        print(f"حدث خطأ: {e}")
        if "response" in locals() and response and hasattr(response, 'text'):
            print(response.text)
    except Exception as e:
        pass
        
    return {}

def run(num, token, idx, total, bot_mode=False, update_callback=None):
    import html
    logs = [f"━━━━━━━━━━━━━━━\n📱 <b>[{idx}/{total}]</b> <code>{num}</code>"]
    
    def trigger_update(extra=""):
        if bot_mode and update_callback:
            update_callback("\n".join(logs) + (f"\n{extra}" if extra else ""))

    try:
        if not bot_mode: box(f"🚀 [{idx}/{total}] {num}")
        
        h = get_headers(token)
        session = requests.Session()

        if not bot_mode: info("Fetching questions...")
        logs.append("⏳ جاري سحب الأسئلة...")
        trigger_update()
        
        url = "https://api.halan.io/api/v1/game/theme/questions?themeId=11"
        r = session.get(url, headers=h, timeout=25).json()
        qs = r.get('data', [])
        
        logs.pop() # Remove fetching message
        
        if not qs:
            if not bot_mode: err("No questions!")
            msg_srv = html.escape(str(r.get('message', 'لا توجد أسئلة متاحة حالياً')))
            logs.append(f"⚠️ {msg_srv}")
            trigger_update()
            return "\n".join(logs)
        
        if not bot_mode: ok(f"Got {len(qs)} questions")
        logs.append(f"📥 عدد الأسئلة: <b>{len(qs)}</b>")
        trigger_update()

        cache = load_question_cache()
        ans = {}
        from_cache_qids = set()
        uncached_qs = []

        for q in qs:
            qid = str(q['id'])
            opts = [q.get('option1'), q.get('option2'), q.get('option3'), q.get('option4')]
            cached_entry = cache.get(qid)
            cached_text = (
                cached_entry.get("answer_text")
                if isinstance(cached_entry, dict)
                else (cached_entry if isinstance(cached_entry, str) else None)
            )
            matched_idx = None
            if cached_text:
                for opt_idx, opt_val in enumerate(opts, 1):
                    if opt_val and str(opt_val).strip() == str(cached_text).strip():
                        matched_idx = opt_idx
                        break
            if matched_idx is not None:
                ans[qid] = matched_idx
                from_cache_qids.add(qid)
            else:
                uncached_qs.append(q)

        ai_ans = {}
        if uncached_qs:
            if not bot_mode: info(f"Cache hit: {len(from_cache_qids)} | Asking AI for {len(uncached_qs)} questions...")
            logs.append(f"🧠 من البنك: <b>{len(from_cache_qids)}</b> | 🤖 جاري حل <b>{len(uncached_qs)}</b> بالـ AI...")
            trigger_update()
            ai_ans = get_ai_answers(uncached_qs)
            logs[-1] = f"🧠 من البنك: <b>{len(from_cache_qids)}</b> | 🤖 من الـ AI: <b>{len(uncached_qs)}</b>"
        else:
            if not bot_mode: ok(f"All {len(qs)} questions solved from cache!")
            logs.append(f"⚡ تم الحل بالكامل من بنك الأسئلة (<b>{len(from_cache_qids)}/{len(qs)}</b>) بدون AI")
            trigger_update()

        for q in uncached_qs:
            qid = str(q['id'])
            if qid in ai_ans and 1 <= ai_ans[qid] <= 4:
                ans[qid] = ai_ans[qid]
            else:
                ans[qid] = random.randint(1, 4)

        session.post("https://api.halan.io/api/v1/game/puzzle/start", headers=h, timeout=25)

        if not bot_mode: print(f"\n📤 Sending answers...\n")
        logs.append("📤 جاري إرسال الإجابات...")
        trigger_update()
        
        successes = 0
        correct_count = 0
        saved_new_count = 0
        cache_dirty = False
        newly_added = {}
        deleted_qids = []

        for i, q in enumerate(qs, 1):
            qid = str(q['id'])
            q_text = q.get('name') or q.get('question') or q.get('title') or q.get('text') or ''
            opts = [q.get('option1'), q.get('option2'), q.get('option3'), q.get('option4')]
            a_idx = ans[qid]
            answer = opts[a_idx-1] if opts[a_idx-1] else ""
            
            url = "https://api.halan.io/api/v1/game/puzzle/score/update"
            pay = {"answer": answer, "questionId": int(qid), "time": random.randint(19990, 20000)}
            
            rr = session.post(url, json=pay, headers=h, timeout=25)
            is_right = None
            if rr.status_code == 200:
                successes += 1
                try:
                    is_right = _check_is_right_answer(rr.json())
                except Exception:
                    is_right = None

                if is_right is True:
                    correct_count += 1
                    if answer and qid not in cache:
                        entry = {
                            "answer_text": answer,
                            "question": q_text,
                        }
                        cache[qid] = entry
                        newly_added[qid] = entry
                        saved_new_count += 1
                        cache_dirty = True
                elif is_right is False and qid in cache:
                    del cache[qid]
                    deleted_qids.append(qid)
                    cache_dirty = True

            if not bot_mode:
                mark = "✅" if is_right is True else ("❌" if is_right is False else ("✓" if rr.status_code == 200 else "✗"))
                print(mark, end='', flush=True)
                if i % 10 == 0:
                    print(f" [{i}/{len(qs)}]")
                    
            if bot_mode and i % 5 == 0:
                trigger_update(f"⏳ التقدم: <b>[{i}/{len(qs)}]</b>")

        if cache_dirty:
            save_question_cache(cache)
            if newly_added or deleted_qids:
                try:
                    from Halan.utils import sync_questions_bank_action
                    sync_questions_bank_action({
                        "action": "sync",
                        "items": newly_added,
                        "qids": deleted_qids,
                    })
                except Exception:
                    pass
        
        if not bot_mode: print(f"\n\n✨ Done!")
        extra_cache_info = f" | 💾 +{saved_new_count} للبنك" if saved_new_count > 0 else ""
        logs[-1] = f"✅ مرسلة: <b>{successes}/{len(qs)}</b> | صح: <b>{correct_count}/{len(qs)}</b>{extra_cache_info}"
        trigger_update()
        
        return "\n".join(logs)
        
    except Exception as e:
        if not bot_mode: err(f"Error: {e}")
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

def wait(seconds):
    for i in range(seconds, 0, -1):
        print(f"⏳ Waiting {i} seconds...", end='\r')
        time.sleep(1)
    print(" " * 30, end='\r')

def _extract_token(val):
    tok = val.get("acctoken", "") if isinstance(val, dict) else str(val or "")
    return str(tok).strip()

def _filter_active_accounts(accs_dict):
    if not isinstance(accs_dict, dict):
        return {}
    return {num: data for num, data in accs_dict.items() if _extract_token(data)}

def _build_game_header(mode_label, count):
    from Halan.utils import get_egypt_time_str
    return (
        "━━━━━━━━━━━━━━━\n"
        f"🎮 <b>لعبة الأسئلة ({mode_label})</b>\n"
        "━━━━━━━━━━━━━━━\n"
        f"• <b>الحسابات المفعلة:</b> <code>{count}</code>\n"
        f"• <b>وقت البدء (مصر):</b> <code>{get_egypt_time_str()}</code>\n"
    )

def _play_random_loop(play_accs, title, finish_msg, bot, chat_id, message_id, stop_event=None):
    from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
    from Halan.utils import SafeMessageTracker
    sync_question_cache_from_server()
    nums = list(play_accs.keys())

    stop_markup = None
    if stop_event is not None:
        stop_markup = InlineKeyboardMarkup()
        stop_markup.add(InlineKeyboardButton("⏹ إيقاف بعد الحساب الحالي", callback_data="stop_random_game"))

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

        tok = _extract_token(play_accs[num])
        if not tok:
            continue

        def update_cb(current_log):
            tracker.update_progress(current_log)

        res = run(num, tok, cur, total, bot_mode=True, update_callback=update_cb)
        tracker.append_result(res)
        completed += 1

        if stop_event is not None and stop_event.is_set():
            if cur != total:
                stopped_early = True
            break

        if cur != total:
            try:
                from core.contorl_data import get_game_delay
                min_wt, max_wt = get_game_delay()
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
        tracker.finish(f"━━━━━━━━━━━━━━━\n⏹ <b>تم إيقاف اللعبة بعد إتمام {completed}/{total} حساب.</b>\n━━━━━━━━━━━━━━━")
        return False

    tracker.finish(f"━━━━━━━━━━━━━━━\n{finish_msg}\n━━━━━━━━━━━━━━━")
    return True

def bot_main_all(bot, chat_id, message_id):
    from core.task_manager import try_start_game, finish_game
    stop_ev = try_start_game("random_game")
    if stop_ev is None:
        bot.send_message(chat_id, "⚠️ لعبة الأسئلة تعمل بالفعل في الخلفية! يمكنك إيقافها من زر الإيقاف أولاً.")
        return
    try:
        from Halan.utils import load_accounts
        accs = _filter_active_accounts(load_accounts(flatten=True))
        if not accs:
            bot.send_message(chat_id, "❌ لا توجد حسابات مفعلة بتوكن للعب!")
            return

        title = _build_game_header("تشغيل الكل", len(accs))
        _play_random_loop(accs, title, "🎉 <b>انتهى تشغيل جميع الحسابات بنجاح!</b>", bot, chat_id, message_id, stop_event=stop_ev)
    except Exception as e:
        bot.send_message(chat_id, f"❌ حدث خطأ:\n{e}")
    finally:
        finish_game("random_game")

def bot_main_custom(selected_indexes, bot, chat_id, message_id):
    from core.task_manager import try_start_game, finish_game
    stop_ev = try_start_game("random_game")
    if stop_ev is None:
        bot.send_message(chat_id, "⚠️ لعبة الأسئلة تعمل بالفعل في الخلفية! يمكنك إيقافها من زر الإيقاف أولاً.")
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
            
        title = _build_game_header("تحديد مخصص", len(play_accs))
        _play_random_loop(play_accs, title, "✅ <b>انتهى اللعب المخصص بنجاح!</b>", bot, chat_id, message_id, stop_event=stop_ev)
    except Exception as e:
        bot.send_message(chat_id, f"❌ حدث خطأ:\n{e}")
    finally:
        finish_game("random_game")

def bot_main(excluded_group, bot, chat_id, message_id):
    from core.task_manager import try_start_game, finish_game
    stop_ev = try_start_game("random_game")
    if stop_ev is None:
        bot.send_message(chat_id, "⚠️ لعبة الأسئلة تعمل بالفعل في الخلفية! يمكنك إيقافها من زر الإيقاف أولاً.")
        return
    try:
        from Halan.utils import load_accounts
        from core.contorl_data import save_random_day_state
        accs = load_accounts(flatten=False)
        if not accs:
            bot.send_message(chat_id, "❌ لا توجد حسابات للعب!")
            return
            
        play_accs = {}
        day_idx = None
        valid_groups = [g_name for g_name, g_accs in accs.items() if isinstance(g_accs, dict)]
        for idx_g, g_name in enumerate(valid_groups, 1):
            if g_name == excluded_group:
                day_idx = idx_g
            else:
                play_accs.update(_filter_active_accounts(accs[g_name]))
                
        if not play_accs:
            bot.send_message(chat_id, "❌ لا توجد حسابات مفعلة بتوكن للعب بعد الاستبعاد!")
            return
            
        day_label = f"Day {day_idx} • راحة: {excluded_group}" if day_idx else f"باستبعاد {excluded_group}"
        title = _build_game_header(day_label, len(play_accs))
        finished_all = _play_random_loop(play_accs, title, "🎉 <b>انتهى اللعب بنجاح!</b>", bot, chat_id, message_id, stop_event=stop_ev)

        if finished_all and day_idx is not None:
            try:
                save_random_day_state(day_idx, excluded_group)
            except Exception:
                pass
    except Exception as e:
        bot.send_message(chat_id, f"Error: {e}")
    finally:
        finish_game("random_game")

def main():
    accs = load()
    if not accs:
        sys.exit()
        
    nums = list(accs.keys())
    
    show(nums)
    sel = get_day_selection()
    
    print(f"• Accounts: {len(sel)}")
    print(f"• Start: {datetime.now().strftime('%H:%M:%S')}\n")
    
    total = len(sel)
    
    for cur, idx in enumerate(sel, 1):
        n_idx = idx - 1
        
        if n_idx < 0 or n_idx >= len(nums):
            err(f"Invalid: {idx}")
            continue

        num = nums[n_idx]
        tok = accs[num].get("acctoken")
        
        if not tok:
            err(f"No token: {num}")
            continue

        run(num, tok, cur, total)

        if idx != sel[-1]:
            wait(random.randint(1050,2050))
    
    print(f"\n🎉 All Done! 🎉")

if __name__ == "__main__":

    main()
