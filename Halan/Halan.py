import requests
import time
import json
import random
import uuid
import os
import html

# المسار الأساسي لمجلد Halan
HALAN_DIR = os.path.dirname(os.path.abspath(__file__))

from Halan.utils import get_headers, load_accounts


def get_balances():


    raw_data = load_accounts(flatten=False)
    print("DEBUG RAW DATA:", raw_data)

    total_balance = 0
    all_messages = []
    total_accounts = 0

    for group_name, group_accs in raw_data.items():
        if not isinstance(group_accs, dict):
            continue
            
        current_group_msgs = []
        
        for number, token_data in group_accs.items():
            token = token_data.get("acctoken") if isinstance(token_data, dict) else token_data
            if not token:
                continue
            
            total_accounts += 1
            
            try:
                headers = get_headers(token)

                # الرصيد
                balance_url = "https://api.halan.io/api/v1/user/getBalance"
                balan = requests.get(balance_url, headers=headers).json()["data"]["balance"]

                # الاسم
                name_url = "https://api.halan.io/api/v1/user/me"
                name = requests.get(name_url, headers=headers).json()["data"]["firstName"]

                net = balan * 0.7
                total_balance += balan

                # الرانك
                url_rank = 'https://api.halan.io/api/v1/game/puzzle/user/rank?isDayBefore=false'
                req_rank = requests.get(url_rank, headers=headers).json()
                message = ""

                if "Game not played for that day" in req_rank.get("message", ""):
                    message = req_rank["message"]
                    score = rank = "-"
                else:
                    score = req_rank['data'].get('score', '-')
                    rank = req_rank['data'].get('rank', '-')

                # التقدم
                trivia_50k_reward = requests.get(
                    url='https://api.halan.io/api/v1/game/missions/get',
                    headers=headers
                ).json()['data'][2]

                progress_info = f"count => {trivia_50k_reward['progress']['count']}   from  total => {trivia_50k_reward['progress']['total']}"

                html_message = (
                    f"<b>💳 الرقم:</b> <code>{number}</code>\n"
                    f"<b>👤 الاسم:</b> {name}\n"
                    f"<b>💰 الرصيد:</b> {balan}\n"
                    f"<b>🌐 الصافي:</b> {net:.2f}\n"
                    + (
                        f"<b>📩 الرسالة:</b> {message}\n"
                        if message
                        else f"<b>🏆 السكور:</b> {score}\n<b>📊 الرانك:</b> {rank}\n"
                    )
                    +
                    f"<b>🔁 المحاولات:</b> {progress_info}\n"
                    "━━━━━━━━━━━━━━━"
                )

                current_group_msgs.append(html_message)

            except Exception as e:
                error_msg = f"📱 <code>{number}</code> | ❌ خطأ: {html.escape(str(e))}"
                current_group_msgs.append(error_msg)

            time.sleep(1)

        # إضافة رسالة المجموعة
        if current_group_msgs:
            count = len(current_group_msgs)
            start_idx = total_accounts - count + 1
            end_idx = total_accounts
            group_header = f"📊 <b>{group_name} ({count} حسابات) | [{start_idx}] ➞ [{end_idx}]</b>\n━━━━━━━━━━━━━━━━━━━\n"
            all_messages.append(group_header + "\n".join(current_group_msgs))

    # إضافة الإجمالي كرسالة منفصلة
    total_msg = (
        f"<b>🧮 الملخص النهائي</b>\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"<b>📌 إجمالي الرصيد:</b> {total_balance}\n"
        f"<b>✅ إجمالي الصافي:</b> {total_balance*0.7:.2f}\n"
        f"<b>📱 عدد الأرقام:</b> {total_accounts}"
    )
    all_messages.append(total_msg)

    return all_messages
