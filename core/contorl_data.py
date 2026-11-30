import json
import os
import re
import threading
from datetime import datetime, timezone, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETTINGS_FILE = os.path.join(BASE_DIR, "Settings.json")
_SETTINGS_LOCK = threading.RLock()


def _load_json(file_path, default_data):
    with _SETTINGS_LOCK:
        if not os.path.exists(file_path):
            _save_json(file_path, default_data)
            return default_data
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return default_data


def _save_json(file_path, data):
    with _SETTINGS_LOCK:
        tmp_path = f"{file_path}.tmp"
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        os.replace(tmp_path, file_path)


def get_settings_data():
    with _SETTINGS_LOCK:
        data = _load_json(SETTINGS_FILE, {"bot_settings": {}}).get("bot_settings", {})
        return data if isinstance(data, dict) else {}


def save_settings_data(settings_data):
    with _SETTINGS_LOCK:
        _save_json(SETTINGS_FILE, {"bot_settings": settings_data})


def get_egypt_now():
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Africa/Cairo"))
    except Exception:
        return datetime.now(timezone(timedelta(hours=2)))


def get_egypt_date_str():
    return get_egypt_now().strftime("%Y-%m-%d")


def get_egypt_hhmm_str():
    return get_egypt_now().strftime("%H:%M")


def parse_flexible_time(raw_text: str):
    """
    يحول صيغ الوقت المرنة (مثل '15:30', '15', '3:30 م', '11 م', '9 ص', '11pm', '١١:٠٠ م')
    إلى صيغة 24 ساعة القياسية 'HH:MM'، أو يرجع None إذا كانت غير صالحة.
    """
    if not raw_text:
        return None
    ar_digits = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    s = raw_text.translate(ar_digits).strip().lower()

    is_pm = any(tok in s for tok in ("م", "مساء", "pm"))
    is_am = any(tok in s for tok in ("ص", "صباح", "am"))
    if is_pm and is_am:
        return None

    m = re.search(r"^[^\d]*(\d{1,2})(?::(\d{1,2}))?[^\d]*$", s)
    if not m:
        return None

    hour = int(m.group(1))
    minute = int(m.group(2)) if m.group(2) is not None else 0

    if minute < 0 or minute > 59:
        return None

    if is_pm or is_am:
        if hour < 1 or hour > 12:
            return None
        if is_pm and hour != 12:
            hour += 12
        elif is_am and hour == 12:
            hour = 0
    else:
        if hour < 0 or hour > 23:
            return None

    return f"{hour:02d}:{minute:02d}"


def format_time_ar(hhmm: str) -> str:
    """يحول '15:00' إلى '03:00 م' للعرض الواضح للمستخدم."""
    try:
        parts = str(hhmm).split(":")
        h = int(parts[0])
        m = int(parts[1])
        period = "ص" if h < 12 else "م"
        h12 = h % 12
        if h12 == 0:
            h12 = 12
        return f"{h12:02d}:{m:02d} {period}"
    except Exception:
        return str(hhmm)


DEFAULT_AUTO_PLAY = {
    "enabled": False,
    "ask_before_start": True,
    "start_time": "15:00",
    "fallback_time": "23:00",
    "asked_date": None,
    "prompt_msg_id": None,
    "skipped_date": None,
    "auto_started_date": None,
}


def create_default_settings():
    with _SETTINGS_LOCK:
        settings = get_settings_data()
        changed = False
        if "maintenance" not in settings:
            settings["maintenance"] = False
            changed = True
        if "delays" not in settings:
            settings["delays"] = {
                "game_min": 100,
                "game_max": 156,
                "mouled_min": 100,
                "mouled_max": 156,
            }
            changed = True
        if "auto_play" not in settings or not isinstance(settings.get("auto_play"), dict):
            settings["auto_play"] = dict(DEFAULT_AUTO_PLAY)
            changed = True
        else:
            for k, v in DEFAULT_AUTO_PLAY.items():
                if k not in settings["auto_play"]:
                    settings["auto_play"][k] = v
                    changed = True
        if changed:
            save_settings_data(settings)


create_default_settings()


def get_maintenance_db():
    with _SETTINGS_LOCK:
        settings = get_settings_data()
        return settings.get("maintenance", False)


def set_maintenance_db(status: bool):
    with _SETTINGS_LOCK:
        settings = get_settings_data()
        settings["maintenance"] = status
        save_settings_data(settings)


def get_delays_db():
    with _SETTINGS_LOCK:
        settings = get_settings_data()
        delays = settings.get("delays", {})
        return {
            "game_min": delays.get("game_min", 100),
            "game_max": delays.get("game_max", 156),
            "mouled_min": delays.get("mouled_min", 100),
            "mouled_max": delays.get("mouled_max", 156),
        }


def set_delays_db(target: str, min_sec: int, max_sec: int):
    with _SETTINGS_LOCK:
        settings = get_settings_data()
        if "delays" not in settings:
            settings["delays"] = {}

        min_val = min(min_sec, max_sec)
        max_val = max(min_sec, max_sec)

        if target in ["game", "both"]:
            settings["delays"]["game_min"] = min_val
            settings["delays"]["game_max"] = max_val
        if target in ["mouled", "both"]:
            settings["delays"]["mouled_min"] = min_val
            settings["delays"]["mouled_max"] = max_val

        save_settings_data(settings)


def get_game_delay():
    delays = get_delays_db()
    return delays["game_min"], delays["game_max"]


def get_mouled_delay():
    delays = get_delays_db()
    return delays["mouled_min"], delays["mouled_max"]


def get_random_day_state():
    with _SETTINGS_LOCK:
        settings = get_settings_data()
        state = settings.get("random_day_state", {})
        if not isinstance(state, dict):
            return {}
        return {
            "last_day_idx": state.get("last_day_idx"),
            "last_excluded_group": state.get("last_excluded_group"),
            "last_date": state.get("last_date"),
            "last_time": state.get("last_time"),
        }


def save_random_day_state(day_idx, excluded_group):
    from Halan.utils import get_egypt_time_str
    with _SETTINGS_LOCK:
        settings = get_settings_data()
        settings["random_day_state"] = {
            "last_day_idx": day_idx,
            "last_excluded_group": excluded_group,
            "last_date": get_egypt_date_str(),
            "last_time": get_egypt_time_str(),
        }
        save_settings_data(settings)


def get_auto_play_settings() -> dict:
    with _SETTINGS_LOCK:
        settings = get_settings_data()
        ap = settings.get("auto_play", {})
        if not isinstance(ap, dict):
            ap = {}
        merged = dict(DEFAULT_AUTO_PLAY)
        merged.update(ap)
        return merged


def update_auto_play_settings(**updates) -> dict:
    with _SETTINGS_LOCK:
        settings = get_settings_data()
        ap = settings.get("auto_play", {})
        if not isinstance(ap, dict):
            ap = {}
        merged = dict(DEFAULT_AUTO_PLAY)
        merged.update(ap)
        merged.update(updates)
        settings["auto_play"] = merged
        save_settings_data(settings)
        return dict(merged)
