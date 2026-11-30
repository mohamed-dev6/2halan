import html
import importlib.util
import os
import threading
import time
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

from core.config import ADMIN_ID
from core.contorl_data import (
    format_time_ar,
    get_auto_play_settings,
    get_egypt_date_str,
    get_egypt_hhmm_str,
    get_random_day_state,
    update_auto_play_settings,
)
from core.task_manager import is_game_running
from Halan.utils import filter_active_accounts, load_accounts

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RANDOM_SCRIPT_PATH = os.path.join(BASE_DIR, "Halan", "randomv2.0.py")

_SCHEDULER_LOCK = threading.Lock()
_SCHEDULER_STARTED = False
_FAILED_FETCH_ATTEMPTS = {}  # date_str -> int


def resolve_next_day_target():
    """
    يجلب الحسابات ويحدد الدور القادم:
    يرجع (next_day_idx, excluded_group_name, play_count) أو (None, None, 0) عند فشل الاتصال.
    """
    accs = load_accounts(flatten=False)
    if not accs or not isinstance(accs, dict):
        return None, None, 0

    groups = []
    for g_name, g_accs in accs.items():
        if isinstance(g_accs, dict):
            active_accs = filter_active_accounts(g_accs)
            groups.append((g_name, len(active_accs)))

    if not groups:
        return None, None, 0

    day_state = get_random_day_state()
    last_day_idx = day_state.get("last_day_idx")
    num_groups = len(groups)

    if isinstance(last_day_idx, int) and 1 <= last_day_idx <= num_groups:
        next_day_idx = (last_day_idx % num_groups) + 1
    else:
        next_day_idx = 1

    excluded_group = groups[next_day_idx - 1][0]
    play_count = sum(cnt for g_name, cnt in groups if g_name != excluded_group and cnt > 0)
    return next_day_idx, excluded_group, play_count


def launch_scheduled_random_game(bot, excluded_group: str, day_idx: int, reason_title: str, reuse_msg_id=None):
    """يشغل لعبة الأسئلة للدور المحدد في Thread مستقل ويرسل/يحدث رسالة التقدم للأدمن."""
    header_notice = (
        "━━━━━━━━━━━━━━━\n"
        f"{reason_title}\n"
        f"⏳ جاري بدء <b>Day {day_idx}</b> تلقائياً...\n"
        "━━━━━━━━━━━━━━━"
    )
    target_msg_id = None
    if reuse_msg_id:
        try:
            bot.edit_message_text(
                header_notice,
                ADMIN_ID,
                reuse_msg_id,
                parse_mode="HTML",
            )
            target_msg_id = reuse_msg_id
        except Exception:
            target_msg_id = None

    if target_msg_id is None:
        sent = bot.send_message(ADMIN_ID, header_notice, parse_mode="HTML")
        target_msg_id = sent.message_id

    spec = importlib.util.spec_from_file_location("randomv2", RANDOM_SCRIPT_PATH)
    randomv2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(randomv2)

    threading.Thread(
        target=randomv2.bot_main,
        args=(excluded_group, bot, ADMIN_ID, target_msg_id),
        daemon=True,
    ).start()


def _scheduler_tick(bot):
    ap = get_auto_play_settings()
    if not ap.get("enabled"):
        return

    today_str = get_egypt_date_str()
    now_hhmm = get_egypt_hhmm_str()

    # إذا تم اللعب اليوم بالفعل (يدوياً أو تلقائياً) لا تفعل شيئاً
    day_state = get_random_day_state()
    if day_state.get("last_date") == today_str and isinstance(day_state.get("last_day_idx"), int):
        return

    # إذا ألغى المستخدم اليوم أو بدأ التشغيل التلقائي اليوم بالفعل
    if ap.get("skipped_date") == today_str or ap.get("auto_started_date") == today_str:
        return

    # إذا كانت اللعبة شغالة حالياً في الخلفية
    if is_game_running("random_game"):
        return

    start_time = str(ap.get("start_time") or "15:00")
    fallback_time = str(ap.get("fallback_time") or "23:00")
    ask_before = bool(ap.get("ask_before_start", True))

    # الوضع الأول: يبدأ فوراً بدون سؤال عند حلول start_time
    if not ask_before:
        if now_hhmm < start_time:
            return

        day_idx, excluded_group, play_count = resolve_next_day_target()
        if not excluded_group or play_count <= 0:
            tries = _FAILED_FETCH_ATTEMPTS.get(today_str, 0) + 1
            _FAILED_FETCH_ATTEMPTS[today_str] = tries
            if tries >= 4:
                update_auto_play_settings(auto_started_date=today_str)
                try:
                    bot.send_message(
                        ADMIN_ID,
                        "⚠️ <b>التشغيل التلقائي:</b> تعذر جلب الحسابات المفعلة من السيرفر بعد عدة محاولات اليوم.",
                        parse_mode="HTML",
                    )
                except Exception:
                    pass
            return

        _FAILED_FETCH_ATTEMPTS.pop(today_str, None)
        update_auto_play_settings(auto_started_date=today_str)
        launch_scheduled_random_game(
            bot,
            excluded_group,
            day_idx,
            f"🤖 <b>التشغيل التلقائي اليومي ({format_time_ar(start_time)})</b>",
        )
        return

    # الوضع الثاني: يسأل قبل البدء (مع بدء تلقائي احتياطي عند fallback_time إذا لم يرد)
    # 1) إذا وصل وقت البدء الإجباري الاحتياطي (مثلاً 11:00 م) ولم يلعب ولم يتخطَّ
    if now_hhmm >= fallback_time:
        day_idx, excluded_group, play_count = resolve_next_day_target()
        if not excluded_group or play_count <= 0:
            tries = _FAILED_FETCH_ATTEMPTS.get(today_str, 0) + 1
            _FAILED_FETCH_ATTEMPTS[today_str] = tries
            if tries >= 4:
                update_auto_play_settings(auto_started_date=today_str)
                try:
                    bot.send_message(
                        ADMIN_ID,
                        "⚠️ <b>التشغيل التلقائي الاحتياطي:</b> تعذر جلب الحسابات المفعلة من السيرفر.",
                        parse_mode="HTML",
                    )
                except Exception:
                    pass
            return

        _FAILED_FETCH_ATTEMPTS.pop(today_str, None)
        reuse_id = ap.get("prompt_msg_id") if ap.get("asked_date") == today_str else None
        update_auto_play_settings(auto_started_date=today_str, prompt_msg_id=None)
        launch_scheduled_random_game(
            bot,
            excluded_group,
            day_idx,
            f"🕚 <b>بدء تلقائي (لم يتم الرد قبل {format_time_ar(fallback_time)})</b>",
            reuse_msg_id=reuse_id,
        )
        return

    # 2) إذا وصل وقت السؤال الأساسي (قبل fallback_time) ولم يُسأل اليوم بعد
    if now_hhmm >= start_time and ap.get("asked_date") != today_str:
        day_idx, excluded_group, play_count = resolve_next_day_target()
        if day_idx is None:
            tries = _FAILED_FETCH_ATTEMPTS.get(f"ask_{today_str}", 0) + 1
            _FAILED_FETCH_ATTEMPTS[f"ask_{today_str}"] = tries
            if tries < 4:
                return
            day_idx_label = "القادم"
            count_label = ""
        else:
            _FAILED_FETCH_ATTEMPTS.pop(f"ask_{today_str}", None)
            day_idx_label = f"Day {day_idx}"
            count_label = f" ({play_count} حساب)"

        board = InlineKeyboardMarkup(row_width=2)
        board.row(
            InlineKeyboardButton("▶️ ابدأ الآن", callback_data=f"ap_confirm:{today_str}"),
            InlineKeyboardButton("✖️ تخطي اليوم", callback_data=f"ap_skip:{today_str}"),
        )
        prompt_text = (
            "━━━━━━━━━━━━━━━\n"
            "🤖 <b>موعد اللعب التلقائي اليومي</b>\n"
            "━━━━━━━━━━━━━━━\n"
            f"📅 <b>الدور المقترح:</b> <code>{html.escape(day_idx_label)}</code>{count_label}\n"
            f"🕚 <b>ملاحظة:</b> إذا لم ترد قبل الساعة <b>{format_time_ar(fallback_time)}</b> سيبدأ اللعب تلقائياً.\n"
            "━━━━━━━━━━━━━━━\n"
            "هل تريد بدء التشغيل الآن؟ 👇"
        )
        try:
            sent = bot.send_message(ADMIN_ID, prompt_text, reply_markup=board, parse_mode="HTML")
            update_auto_play_settings(asked_date=today_str, prompt_msg_id=sent.message_id)
        except Exception as e:
            print(f"[AutoPlay Scheduler] Failed to send prompt: {e}")


def _scheduler_loop(bot):
    while True:
        try:
            _scheduler_tick(bot)
        except Exception as e:
            print(f"[AutoPlay Scheduler Error] {e}")
        time.sleep(15)


def start_auto_play_scheduler(bot):
    global _SCHEDULER_STARTED
    with _SCHEDULER_LOCK:
        if _SCHEDULER_STARTED:
            return
        _SCHEDULER_STARTED = True
        t = threading.Thread(target=_scheduler_loop, args=(bot,), daemon=True)
        t.start()
