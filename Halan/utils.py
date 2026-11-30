import random
import uuid
import base64
import json
import os
import time
import requests
import re
import binascii
from datetime import datetime, timezone, timedelta
from Crypto.Cipher import AES

def get_egypt_time_str():
    try:
        from zoneinfo import ZoneInfo
        now = datetime.now(ZoneInfo("Africa/Cairo"))
    except Exception:
        now = datetime.now(timezone(timedelta(hours=2)))
    time_part = now.strftime("%I:%M:%S")
    period = "صباحاً" if now.hour < 12 else "مساءً"
    return f"{time_part} {period}"

def extract_token(val):
    tok = val.get("acctoken", "") if isinstance(val, dict) else str(val or "")
    return str(tok).strip()

def filter_active_accounts(accs_dict):
    if not isinstance(accs_dict, dict):
        return {}
    return {num: data for num, data in accs_dict.items() if extract_token(data)}

def get_device_info():
    realistic_devices = {
        "Samsung": {
            "manufacturer": ["Samsung"],
            "models": ["SM-A135F", "SM-A525F", "SM-A325F", "SM-M127F", "SM-G998B", "SM-S918B", "SM-A245F", "SM-A145F", "SM-A546E", "SM-A346E", "SM-A736B", "SM-A042F", "SM-A045F", "SM-A035F", "SM-A125F", "SM-A225F", "SM-A235F", "SM-A315F", "SM-A515F", "SM-A528B", "SM-A536E", "SM-A715F", "SM-A725F", "SM-M225FV", "SM-M325FV", "SM-M526B", "SM-S901B", "SM-S908B", "SM-F711B", "SM-F926B", "SM-G981B", "SM-G975F"]
        },
        "Xiaomi": {
            "manufacturer": ["Xiaomi", "Poco", "Redmi"],
            "models": ["2201117TG", "2201116PG", "M2102J20SG", "220333QAG", "23028RN4DG", "22101316G", "23049PCD8G", "25098RA98G", "2107113SG", "21061119AL", "21091116AG", "2201116SG", "2201116TI", "22021211RG", "22031116BG", "22101320G", "2210132G", "22111317PG", "23021RAAEG", "23053RN02A", "23129RN51X", "MZB09XFIN", "M2004J19C", "M2007J20CG", "M2010J19CG"]
        },
        "Oppo": {
            "manufacturer": ["Oppo"],
            "models": ["CPH2269", "CPH2385", "CPH2363", "CPH2473", "CPH2521", "CPH2349", "CPH2481", "CPH2270", "CPH2015", "CPH2059", "CPH2083", "CPH2095", "CPH2113", "CPH2127", "CPH2159", "CPH2185", "CPH2203", "CPH2205", "CPH2239", "CPH2251", "CPH2325", "CPH2343", "CPH2359", "CPH2371", "CPH2477", "CPH2525"]
        },
        "Vivo": {
            "manufacturer": ["Vivo"],
            "models": ["V2111", "V2205", "V2239", "V2250", "V2130", "V2231", "V2310", "V2507", "V2026", "V2027", "V2029", "V2039", "V2043", "V2050", "V2058", "V2109", "V2110", "V2124", "V2134", "V2145", "V2158", "V2202", "V2204", "V2247", "V2314", "V2318"]
        },
        "Realme": {
            "manufacturer": ["Realme"],
            "models": ["RMX3231", "RMX3269", "RMX3363", "RMX3511", "RMX3630", "RMX3710", "RMX3830", "RMX2001", "RMX2020", "RMX2103", "RMX2151", "RMX2185", "RMX2193", "RMX3081", "RMX3085", "RMX3151", "RMX3191", "RMX3201", "RMX3241", "RMX3261", "RMX3286", "RMX3311", "RMX3371", "RMX3393", "RMX3430", "RMX3461", "RMX3501", "RMX3511", "RMX3521", "RMX3551", "RMX3571", "RMX3581"]
        }
    }

    selected_brand = random.choice(list(realistic_devices.keys()))
    brand_data = realistic_devices[selected_brand]
    
    manufacturer = random.choice(brand_data["manufacturer"])
    model = random.choice(brand_data["models"])

    os_versions = ["11", "12", "13", "14", "16"]
    os_ver = random.choice(os_versions)

    part1 = random.randint(4000, 10000)
    part2 = random.randint(1000000000, 1999999999)
    part3 = random.randint(30000000, 99999999)

    return f"phablet;{selected_brand};{model};Android;{os_ver};{manufacturer};ar;{part1};{part2};{part3};{str(uuid.uuid4())}"

def encode_base64(data: str) -> str:
    return base64.b64encode(data.encode()).decode()

def get_coordinates():
    lat_offset = (random.random() * 0.2) - 0.1
    lng_offset = (random.random() * 0.2) - 0.1
    lat = f"{(30.915016174316406 + lat_offset):.15f}"
    lng = f"{(30.753494262695312 + lng_offset):.15f}"
    return lat, lng

def get_headers(token, content_type="application/json; charset=UTF-8"):
    lat, lng = get_coordinates()
    headers = {
        "Authorization": f"Bearer {token}",
        "selectedCountry": "",
        "storeVersion": "6.3.24",
        "language": "ar",
        "version": "36400111",
        "device": get_device_info(),
        "lat": lat,
        "long": lng,
        "Host": "api.halan.io",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
        "User-Agent": "okhttp/4.12.0"
    }
    if content_type:
        headers["Content-Type"] = content_type
    return headers
_COOKIE_CACHE = {"cookie": None, "time": 0}

def get_bypass_cookie(force_refresh=False):
    now = time.time()
    if not force_refresh and _COOKIE_CACHE["cookie"] and (now - _COOKIE_CACHE["time"] < 300):
        return _COOKIE_CACHE["cookie"]

    url = 'https://reco-app.freedev.app/R_Fakka/products.php'
    headers = {
        'Host': 'reco-app.freedev.app',
        'User-Agent': 'okhttp/4.12.0',
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=15)
        html = response.text
        
        a_match = re.search(r'var a=toNumbers\("([0-9a-f]+)"\)', html)
        b_match = re.search(r'b=toNumbers\("([0-9a-f]+)"\)', html)
        c_match = re.search(r'c=toNumbers\("([0-9a-f]+)"\)', html)
        
        if a_match and b_match and c_match:
            key_hex = a_match.group(1)
            iv_hex = b_match.group(1)
            cipher_hex = c_match.group(1)
            
            key = binascii.unhexlify(key_hex)
            iv = binascii.unhexlify(iv_hex)
            ciphertext = binascii.unhexlify(cipher_hex)
            
            cipher = AES.new(key, AES.MODE_CBC, iv)
            decrypted_bytes = cipher.decrypt(ciphertext)
            decrypted_hex = binascii.hexlify(decrypted_bytes).decode('utf-8')
            
            cookie_val = f"__test={decrypted_hex}"
            _COOKIE_CACHE["cookie"] = cookie_val
            _COOKIE_CACHE["time"] = time.time()
            return cookie_val
            
    except Exception as e:
        print(f"Error generating cookie: {e}")
        
    return _COOKIE_CACHE["cookie"]

def load_accounts(flatten=False):
    for attempt in range(2):
        cookie = get_bypass_cookie(force_refresh=(attempt > 0))
        if not cookie:
            continue
            
        accounts_url = "https://reco-app.freedev.app/R_Fakka/halan/acounts.php"
        headers = {
            'Host': 'reco-app.freedev.app',
            'User-Agent': 'okhttp/4.12.0',
            'Cookie': cookie
        }
        
        try:
            response = requests.get(accounts_url, headers=headers, timeout=60)
            if response.status_code == 200:
                try:
                    data = response.json()
                    if isinstance(data, dict) and "error" in data and len(data) == 1:
                        print(f"❌ خطأ من السيرفر: {data['error']}")
                        return {}
                    if flatten:
                        flat_data = {}
                        def flatten_dict(d):
                            for k, v in d.items():
                                if isinstance(v, dict) and "acctoken" not in v:
                                    flatten_dict(v)
                                else:
                                    flat_data[k] = v
                        flatten_dict(data)
                        return flat_data
                    return data
                except json.JSONDecodeError:
                    if attempt == 0:
                        continue
                    print("❌ فشل في قراءة البيانات كـ JSON، استجابة السيرفر:")
                    print(response.text[:300])
            else:
                print(f"❌ حدث خطأ، الكود: {response.status_code}")
        except Exception as e:
            print(f"Error fetching accounts from API: {e}")
            
    print("⚠️ فشل جلب الحسابات من الـ API.")
    return {}

def send_accounts_action(payload: dict) -> dict:
    """
    إرسال أمر تعديل (POST) إلى ملف الـ PHP على السيرفر لتحديث accountsV2.json
    """
    accounts_url = "https://reco-app.freedev.app/R_Fakka/halan/acounts.php"
    for attempt in range(2):
        cookie = get_bypass_cookie(force_refresh=(attempt > 0))
        if not cookie:
            continue

        headers = {
            'Host': 'reco-app.freedev.app',
            'User-Agent': 'okhttp/4.12.0',
            'Cookie': cookie
        }
        try:
            response = requests.post(
                accounts_url,
                headers=headers,
                data={"payload": json.dumps(payload, ensure_ascii=False)},
                timeout=30
            )
            if response.status_code == 200:
                try:
                    res_json = response.json()
                    if isinstance(res_json, dict) and "status" in res_json:
                        return res_json
                    elif isinstance(res_json, dict) and ("Group 1" in res_json or any(isinstance(v, dict) for v in res_json.values())):
                        return {
                            "status": False,
                            "message": "⚠️ ملف acounts.php على السيرفر لا يزال النسخة القديمة (قراءة فقط)! يرجى رفع كود الـ PHP الجديد على السيرفر."
                        }
                    return {"status": False, "message": f"رد غير متوقع من السيرفر: {str(res_json)[:150]}"}
                except json.JSONDecodeError:
                    if attempt == 0:
                        continue
                    return {"status": False, "message": f"فشل قراءة رد السيرفر كـ JSON: {response.text[:150]}"}
            else:
                return {"status": False, "message": f"خطأ HTTP من السيرفر: {response.status_code}"}
        except Exception as e:
            return {"status": False, "message": f"خطأ اتصال بالسيرفر: {e}"}

    return {"status": False, "message": "تعذر الحصول على كوكي الحماية للاتصال بالسيرفر."}


QUESTIONS_BANK_URL = "https://reco-app.freedev.app/R_Fakka/halan/questions_bank.php"


def fetch_questions_bank():
    """جلب بنك الأسئلة الكامل من ملف الـ PHP على السيرفر. يرجع dict أو None عند الفشل."""
    for attempt in range(2):
        cookie = get_bypass_cookie(force_refresh=(attempt > 0))
        if not cookie:
            continue

        headers = {
            'Host': 'reco-app.freedev.app',
            'User-Agent': 'okhttp/4.12.0',
            'Cookie': cookie
        }
        try:
            response = requests.get(QUESTIONS_BANK_URL, headers=headers, timeout=25)
            if response.status_code == 200:
                try:
                    data = response.json()
                    if isinstance(data, dict) and data.get("status") is False:
                        return None
                    if isinstance(data, dict):
                        return data
                except json.JSONDecodeError:
                    if attempt == 0:
                        continue
            elif response.status_code == 404:
                return None
        except Exception as e:
            print(f"Error fetching questions bank from PHP: {e}")

    return None


def fetch_questions_bank_count():
    """جلب عدد الأسئلة المحفوظة في بنك الأسئلة من الـ PHP بسرعة. يرجع int أو None."""
    for attempt in range(2):
        cookie = get_bypass_cookie(force_refresh=(attempt > 0))
        if not cookie:
            continue

        headers = {
            'Host': 'reco-app.freedev.app',
            'User-Agent': 'okhttp/4.12.0',
            'Cookie': cookie
        }
        try:
            response = requests.get(f"{QUESTIONS_BANK_URL}?count=1", headers=headers, timeout=15)
            if response.status_code == 200:
                try:
                    data = response.json()
                    if isinstance(data, dict) and isinstance(data.get("count"), int):
                        return data["count"]
                except json.JSONDecodeError:
                    if attempt == 0:
                        continue
            elif response.status_code == 404:
                return None
        except Exception:
            pass

    return None


def sync_questions_bank_action(payload: dict) -> dict:
    """إرسال تحديث (upsert / delete / sync) لبنك الأسئلة على ملف الـ PHP."""
    for attempt in range(2):
        cookie = get_bypass_cookie(force_refresh=(attempt > 0))
        if not cookie:
            continue

        headers = {
            'Host': 'reco-app.freedev.app',
            'User-Agent': 'okhttp/4.12.0',
            'Cookie': cookie
        }
        try:
            response = requests.post(
                QUESTIONS_BANK_URL,
                headers=headers,
                data={"payload": json.dumps(payload, ensure_ascii=False)},
                timeout=25
            )
            if response.status_code == 200:
                try:
                    res_json = response.json()
                    if isinstance(res_json, dict) and "status" in res_json:
                        return res_json
                except json.JSONDecodeError:
                    if attempt == 0:
                        continue
            else:
                return {"status": False, "message": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"status": False, "message": str(e)}

    return {"status": False, "message": "فشل الاتصال بسيرفر بنك الأسئلة."}

class SafeMessageTracker:
    def __init__(self, bot, chat_id, message_id, title_prefix, max_length=3000, min_interval=1.8, parse_mode=None, reply_markup=None):
        self.bot = bot
        self.chat_id = chat_id
        self.message_id = message_id
        self.title_prefix = title_prefix
        self.max_length = max_length
        self.min_interval = min_interval
        self.parse_mode = parse_mode
        self.reply_markup = reply_markup
        self.last_edit_time = 0.0
        self.current_base_text = title_prefix
        self.part_number = 1

    def edit(self, text, force=False, include_markup=True):
        now = time.time()
        elapsed = now - self.last_edit_time
        if not force and (elapsed < self.min_interval):
            return
        if force and elapsed < 0.6:
            time.sleep(0.6 - elapsed)

        kwargs = {}
        if self.parse_mode:
            kwargs["parse_mode"] = self.parse_mode
        if include_markup and self.reply_markup is not None:
            kwargs["reply_markup"] = self.reply_markup
        try:
            self.bot.edit_message_text(text, self.chat_id, self.message_id, **kwargs)
            self.last_edit_time = time.time()
        except Exception as e:
            err_str = str(e).lower()
            if "too many requests" in err_str or "flood wait" in err_str:
                try:
                    retry_after = getattr(e, 'result_json', {}).get('parameters', {}).get('retry_after', 2)
                    time.sleep(min(retry_after, 4))
                except Exception:
                    time.sleep(1)
            elif "message is too long" in err_str:
                self.split_new_message()
            elif "message is not modified" in err_str:
                pass

    def update_progress(self, current_log):
        self.edit(self.current_base_text + f"\n{current_log}", force=False)

    def append_result(self, result_text):
        if len(self.current_base_text) + len(result_text) + 120 > self.max_length:
            self.split_new_message()

        self.current_base_text += f"\n{result_text}\n"
        self.edit(self.current_base_text, force=True)

    def split_new_message(self):
        continuation = "\n\n<i>(يتبع في الرسالة التالية 👇)</i>" if self.parse_mode == "HTML" else "\n\n(يتبع في الرسالة التالية 👇)"
        kwargs = {"parse_mode": self.parse_mode} if self.parse_mode else {}
        try:
            self.bot.edit_message_text(self.current_base_text + continuation, self.chat_id, self.message_id, **kwargs)
        except Exception:
            pass

        self.part_number += 1
        part_header = f"{self.title_prefix}\n<b>(جزء {self.part_number})</b>\n" if self.parse_mode == "HTML" else f"{self.title_prefix}\n(جزء {self.part_number})\n"
        send_kwargs = dict(kwargs)
        if self.reply_markup is not None:
            send_kwargs["reply_markup"] = self.reply_markup
        try:
            new_msg = self.bot.send_message(self.chat_id, part_header, **send_kwargs)
            self.message_id = new_msg.message_id
            self.current_base_text = part_header
            self.last_edit_time = time.time()
        except Exception as e:
            print("SafeMessageTracker send_message error:", e)

    def show_countdown(self, seconds_rem):
        countdown_str = f"\n⏳ انتظار {seconds_rem} ثانية..." if self.parse_mode == "HTML" else f"\n⏳ Waiting {seconds_rem} seconds..."
        self.edit(self.current_base_text + countdown_str, force=False)

    def finish(self, finish_text):
        self.reply_markup = None
        kwargs = {"parse_mode": self.parse_mode} if self.parse_mode else {}
        try:
            self.bot.edit_message_text(self.current_base_text + f"\n{finish_text}", self.chat_id, self.message_id, **kwargs)
        except Exception:
            try:
                self.bot.send_message(self.chat_id, finish_text, **kwargs)
            except Exception:
                pass