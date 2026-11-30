import requests
import json, os
import random
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from Halan.utils import get_headers, load_accounts

def get_total_balance():
    accounts = load_accounts(flatten=True)

    def fetch_balance(acctoken):
        headers = get_headers(acctoken)

        try:
            r = requests.get(
                "https://api.halan.io/api/v1/user/getBalance",
                headers=headers,
                timeout=10
            )
            return float(r.json()["data"]["balance"])
        except:
            return 0

    total_balance = 0

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [
            executor.submit(fetch_balance, data.get("acctoken"))
            for data in accounts.values()
            if data.get("acctoken")
        ]

        for future in as_completed(futures):
            bal = future.result()
            if bal >= 50:
                total_balance += bal
        
    net_balance = total_balance * 0.7

    return total_balance, net_balance
    #return 0, 0


# # تشغيل
# total, net = get_total_balance()

# print(net)
