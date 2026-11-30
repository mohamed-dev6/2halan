import requests
import json
import os
import random
import uuid
import base64
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from Halan.utils import get_headers, encode_base64

_BAL_CACHE_LOCK = threading.Lock()
_BAL_CACHE = {"data": None, "ts": 0.0}
BALANCE_CACHE_TTL = 120  # دقيقتين


def get_cached_usable_accounts(force_refresh=False):
    """يرجع قائمة الأرصدة من الكاش لو عمرها أقل من دقيقتين، أو يفحص من السيرفر."""
    now = time.time()
    with _BAL_CACHE_LOCK:
        if not force_refresh and _BAL_CACHE["data"] is not None and (now - _BAL_CACHE["ts"] < BALANCE_CACHE_TTL):
            return list(_BAL_CACHE["data"])

    fresh = fetch_usable_accounts()
    with _BAL_CACHE_LOCK:
        _BAL_CACHE["data"] = list(fresh)
        _BAL_CACHE["ts"] = time.time()
    return list(fresh)


def deduct_cached_balance(account_number: str, gross_deducted: float):
    """يخصم المبلغ الإجمالي المسحوب من كاش الأرصدة فوراً بعد نجاح الشحنة."""
    if gross_deducted <= 0:
        return
    acc_str = str(account_number).strip()
    with _BAL_CACHE_LOCK:
        if _BAL_CACHE["data"] is None:
            return
        updated = []
        for num, bal in _BAL_CACHE["data"]:
            if str(num).strip() == acc_str:
                new_bal = round(bal - gross_deducted, 2)
                if new_bal > 0:
                    updated.append((num, new_bal))
            else:
                updated.append((num, bal))
        updated.sort(key=lambda x: x[1], reverse=True)
        _BAL_CACHE["data"] = updated

def check_balance_for_account(acctoken):
    if not acctoken:
        return 0.0, None
    headers = get_headers(acctoken)

    try:
        r = requests.get("https://api.halan.io/api/v1/user/getBalance", headers=headers, timeout=60)
        balance = float(r.json()["data"]["balance"])
        #return 0 , headers
        return balance, headers
    except:
        return 0.0, headers

def fetch_usable_accounts():
    from Halan.utils import load_accounts
    accounts = load_accounts(flatten=True)
    if not accounts:
        return []
        
    usable = []
    
    def check(num, data):
        acctoken = data.get("acctoken")
        if acctoken:
            bal, _ = check_balance_for_account(acctoken)
            if bal > 0:
                return num, bal
        return None
        
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(check, num, data) for num, data in accounts.items()]
        for future in as_completed(futures):
            res = future.result()
            if res:
                usable.append(res)
                
    usable.sort(key=lambda x: x[1], reverse=True)
    return usable

def perform_orange_charge(selected_account_number, charged_number, amount, loop_count, progress_callback=None):
    try:
        amount = float(amount)
    except (ValueError, TypeError):
        return {"status": False, "message": "المبلغ غير صحيح."}
    
    amount_str = f"{amount:.2f}"
    
    from Halan.utils import load_accounts
    accounts = load_accounts(flatten=True)
    
    if not accounts:
        return {"status": False, "message": "ملف الحسابات غير موجود."}
        
    selected_headers = None
    account_balance = 0
    
    acctoken = accounts.get(selected_account_number, {}).get("acctoken")
    if acctoken:
        bal, headers = check_balance_for_account(acctoken)
        if bal >= amount: 
            selected_headers = headers
            account_balance = bal
                
    if not selected_headers:
        return {"status": False, "message": "الرصيد أقل من المطلوب للعملية."}
        
    billTypeCode = "6" # كود أورانج
    successful_loops = 0
    logs = []
    
    for i in range(loop_count):
        try:
            bill_url = (
                "https://api.halan.io/api/v1/fawry/bill?q=" +
                encode_base64(json.dumps({
                    "billTypeCode": billTypeCode,
                    "billingAcct": charged_number
                }))
            )
            
            resp = requests.get(bill_url, headers=selected_headers, timeout=60)
            resp_data = resp.json()
            
            if "data" not in resp_data:
                msg = f"❌ اللفة {i+1}: تعذر السحب ({resp_data.get('message', 'الشبكة لم ترد')})"
                logs.append(msg)
                if progress_callback: progress_callback(msg)
                break
                
            AsyncRqUID = resp_data["data"]["AsyncRqUID"]
            BillingAcct = resp_data["data"]["BillingAcct"]
            ClientTerminalSeqId = resp_data["data"]["ClientTerminalSeqId"]
            
            pay_url = "https://api.halan.io/api/v1/fawry/bill/pay"
            payload = {
                "Amt": amount_str,
                "AsyncRqUID": AsyncRqUID,
                "BillTypeCode": billTypeCode,
                "BillingAcct": BillingAcct,
                "ClientTerminalSeqId": ClientTerminalSeqId,
                "PmtType": "PRE"
            }
            
            pay_response = requests.post(pay_url, headers=selected_headers, json=payload, timeout=60)
            result = pay_response.json()
            
            if "تم بنجاح" in result.get("message", "") or str(result.get("status")) == "200":
                successful_loops += 1
                msg = f"✅ اللفة {i+1}: تمت بنجاح."
                logs.append(msg)
                if progress_callback: progress_callback(msg)
            else:
                msg = f"❌ اللفة {i+1}: جرب قيمة أخرى للإدخال غير الرقم دة."
                logs.append(msg)
                if progress_callback: progress_callback(msg)
                break
                
            # فاصل زمني بين اللوبات بناءً على طلبك
            if i < loop_count - 1:
                time.sleep(20)
                
        except Exception as e:
            error_str = str(e).lower()
            if "timeout" in error_str:
                friendly_msg = "انتهت مهلة الاتصال بالخادم"
            elif "connection" in error_str:
                friendly_msg = "فشل الاتصال بالخادم"
            else:
                friendly_msg = "حدث خطأ غير متوقع في النظام"
                
            msg = f"❌ اللفة {i+1}: {friendly_msg}"
            logs.append(msg)
            if progress_callback: progress_callback(msg)
            break
          
    return {
        "status": True,
        "successful_loops": successful_loops,
        "total_loops": loop_count,
        "logs": logs
    }
