import threading

_LOCK = threading.Lock()
_RUNNING_GAMES = {}  # task_name -> threading.Event (stop_event)
_LOCKED_ACCOUNTS = set()  # account_number currently being charged


def try_start_game(task_name: str):
    """
    يحاول بدء مهمة لعبة (random_game أو mouled_game).
    يرجع stop_event لو نجح، أو None لو اللعبة شغالة بالفعل.
    """
    with _LOCK:
        if task_name in _RUNNING_GAMES:
            return None
        stop_event = threading.Event()
        _RUNNING_GAMES[task_name] = stop_event
        return stop_event


def is_game_running(task_name: str) -> bool:
    with _LOCK:
        return task_name in _RUNNING_GAMES


def request_stop_game(task_name: str) -> bool:
    """يطلب إيقاف اللعبة الجارية بأمان."""
    with _LOCK:
        ev = _RUNNING_GAMES.get(task_name)
        if ev is not None:
            ev.set()
            return True
        return False


def finish_game(task_name: str):
    with _LOCK:
        _RUNNING_GAMES.pop(task_name, None)


def try_lock_account(account_number: str) -> bool:
    """يقفل حساب حالان أثناء الشحن لمنع السحب المزدوج في نفس اللحظة."""
    key = str(account_number).strip()
    with _LOCK:
        if key in _LOCKED_ACCOUNTS:
            return False
        _LOCKED_ACCOUNTS.add(key)
        return True


def unlock_account(account_number: str):
    key = str(account_number).strip()
    with _LOCK:
        _LOCKED_ACCOUNTS.discard(key)


def is_account_locked(account_number: str) -> bool:
    key = str(account_number).strip()
    with _LOCK:
        return key in _LOCKED_ACCOUNTS
