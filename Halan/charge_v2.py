import requests
import json
import time
import datetime
import math
from Halan.utils import get_headers
from Halan.charge_orange import check_balance_for_account, fetch_usable_accounts

def log_halan_error(step, loop_num, status_code, response_text):
    try:
        with open("halan_errors.txt", "a", encoding="utf-8") as f:
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"[{now}] Loop {loop_num} - {step} Failed\n")
            f.write(f"Status: {status_code}\n")
            f.write(f"Response: {response_text}\n")
            f.write("-" * 40 + "\n")
    except Exception:
        pass

def get_primary_field_id(service_id, headers):
    url = f"https://api.halan.io/bill_payment/v1/bill_service/{service_id}"
    try:
        resp = requests.get(url, headers=headers, timeout=30)
        data = resp.json()
        types = data.get("data", {}).get("types", [])
        for t in types:
            if t.get("type") == "PRE":
                return t.get("primaryFieldId")
    except Exception as e:
        print(f"Error fetching primaryFieldId for {service_id}: {e}")
    return None

def perform_v2_charge(selected_account_number, charged_number, amount_input, loop_count, service_id, progress_callback=None):
    try:
        # المستخدم بيكتب الرقم، نخليه Float زي الأول عشان كان شغال بيه
        amount = float(amount_input)
    except (ValueError, TypeError):
        return {"status": False, "message": "المبلغ غير صحيح."}
    
    from Halan.utils import load_accounts
    accounts = load_accounts(flatten=True)
    
    if not accounts:
        return {"status": False, "message": "ملف الحسابات غير موجود."}
        
    selected_headers = None
    account_balance = 0
    
    acctoken = accounts.get(selected_account_number, {}).get("acctoken")
    if acctoken:
        bal, headers = check_balance_for_account(acctoken)
        if round(bal * 0.7, 2) >= amount: 
            selected_headers = headers
            account_balance = bal
                
    if not selected_headers:
        return {"status": False, "message": "الرصيد أقل من المطلوب للعملية."}

    primary_field_id = get_primary_field_id(service_id, selected_headers)
    if not primary_field_id:
        return {"status": False, "message": "فشل في جلب بيانات الخدمة من السيرفر."}
        
    successful_loops = 0
    logs = []
    
    for i in range(loop_count):
        try:
            # 1. Inquire
            inquire_url = "https://api.halan.io/bill_payment/v1/inquire"
            inquire_payload = {
                "amount": amount,
                "billType": "PRE",
                "primaryFieldId": primary_field_id,
                "serviceFields": [
                    {
                        "fieldId": primary_field_id,
                        "fieldLabel": "رقم العميل",
                        "fieldKey": "phone",
                        "fieldValue": charged_number
                    }
                ],
                "serviceId": service_id
            }
            
            inq_resp = requests.post(inquire_url, headers=selected_headers, json=inquire_payload, timeout=60)
            
            try:
                inq_data = inq_resp.json()
            except ValueError:
                log_halan_error("Inquire JSON Error", i+1, inq_resp.status_code, inq_resp.text)
                msg = f"❌ اللفة {i+1}: الخادم أرجع رداً غير مفهوم (ربما ضغط أو رفض للعملية)."
                logs.append(msg)
                if progress_callback: progress_callback(msg)
                break
            
            data_block = inq_data.get("data") or {}
            transactionId = data_block.get("transactionId")
            upgTransactionId = data_block.get("upgTransactionId")
            
            if not transactionId or not upgTransactionId:
                log_halan_error("Inquire Missing IDs", i+1, inq_resp.status_code, inq_resp.text)
                msg = f"❌ اللفة {i+1}: تعذر السحب ({inq_data.get('message', 'النظام يرفض تكرار العملية بسرعة')})."
                logs.append(msg)
                if progress_callback: progress_callback(msg)
                break
            
            # 2. Select Payment Methods
            select_url = f"https://api.halan.io/api/v1/upg/{upgTransactionId}/select-payment-methods"
            select_payload = {"paymentMethods": ["CLOSED_LOOP_WALLET"]}
            sel_resp = requests.post(select_url, headers=selected_headers, json=select_payload, timeout=60)
            if sel_resp.status_code != 200:
                log_halan_error("Select Payment", i+1, sel_resp.status_code, sel_resp.text)
                msg = f"❌ اللفة {i+1}: فشل اختيار طريقة الدفع."
                logs.append(msg)
                if progress_callback: progress_callback(msg)
                break
            
            # 3. Issue Payment
            issue_url = f"https://api.halan.io/api/v1/upg/{upgTransactionId}/issue-payment"
            issue_resp = requests.post(issue_url, headers=selected_headers, json={}, timeout=60)
            if issue_resp.status_code != 200:
                log_halan_error("Issue Payment", i+1, issue_resp.status_code, issue_resp.text)
                msg = f"❌ اللفة {i+1}: فشل إصدار الدفع."
                logs.append(msg)
                if progress_callback: progress_callback(msg)
                break
            
            # 4. Long Polling for status
            check_url = "https://api.halan.io/bill_payment/v1/check_status"
            check_payload = {"transactionId": transactionId, "isLongPooling": True}
            
            payment_success = False
            for poll in range(15):  # Maximum 15 polls (about 30 seconds)
                chk_resp = requests.post(check_url, headers=selected_headers, json=check_payload, timeout=60)
                try:
                    chk_data = chk_resp.json()
                except ValueError:
                    continue # Ignore invalid responses during polling
                status = chk_data.get("data", {}).get("status", "")
                
                if status == "SUCCESS":
                    payment_success = True
                    break
                elif status == "FAILED" or status == "CANCELLED":
                    break
                time.sleep(2)
                
            if payment_success:
                successful_loops += 1
                msg = f"✅ اللفة {i+1}: تمت بنجاح."
                logs.append(msg)
                if progress_callback: progress_callback(msg)
            else:
                msg = f"❌ اللفة {i+1}: فشل الدفع أو تم الرفض."
                logs.append(msg)
                if progress_callback: progress_callback(msg)
                break
                
            # فاصل زمني بين اللوبات (نزوده شوية لتجنب الرفض)
            if i < loop_count - 1:
                time.sleep(35)
                
        except Exception as e:
            error_str = str(e).lower()
            if "timeout" in error_str:
                friendly_msg = "انتهت مهلة الاتصال بالخادم"
            elif "connection" in error_str:
                friendly_msg = "فشل الاتصال بالخادم"
            else:
                friendly_msg = f"خطأ بالنظام: {e.__class__.__name__} - {str(e)[:40]}"
                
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
