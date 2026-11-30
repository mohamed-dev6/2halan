import sys
sys.path.append("d:/Bot_halan")

import requests
import json
from bill_services_categories import get_categories
from core.p import print_ar
# Vodafone,Orange,WE,Etisalat
def get_provider(token, category_name, provider_name):
    category_id = get_categories(token, category_name)
    if category_id == "Action not found":
        return "Category not found"
        
    url = f"https://api.halan.io/bill_payment/v1/category/{category_id}"

    headers = {
        "Authorization": "Bearer eyJhbGciOiJIUzUxMiIsInR5cCI6IkpXVCJ9.eyJTZXNzaW9uSWQiOiIwMTllODg2YS0wM2EyLTdiNTQtOTMyYS0zNDdmZjI1YjhkMjQiLCJQbGF0Zm9ybSI6IkFORFJPSUQiLCJQcm9maWxlVHlwZSI6IkhBTEFOX1VTRVJfUFJPRklMRSIsIlZlcnNpb24iOiIxLjAiLCJpc3MiOiJoYWxhbi5pbyIsInN1YiI6IjY4MWI2YjExYjM5ZjE5NzYwNDA4OTFhMiIsImF1ZCI6WyJhdXRob3JpemF0aW9uIl0sImV4cCI6MTgxMTk0MTEwOSwiaWF0IjoxNzgwNDA1MTA5fQ.PoEoNsuFjbyYC_zKtxKHf7vVHLZNRj7zT0f45nLr2IGiehevBgG2GDQsqOdTt_o-LaIpxJFrYtRTTc-S6iWg4w",
        "selectedCountry": "",
        "storeVersion": "6.3.25",
        "language": "en",
        "version": "36400112",
        "device": "phablet;vivo;V2507;Android;15;vivo;ar;10800;1780404985;36400112;00000000-0000-0000-0000-000000000000",
        "lat": "30.915193557739258",
        "long": "30.754322052001953",
        "Accept-Encoding": "gzip",
        "User-Agent": "okhttp/4.12.0"
    }

    try:
        response = requests.get(url, headers=headers)
        data = response.json()
        providers = data.get('data', {}).get('info', [])
        for provider in providers:
            if provider.get('name') == provider_name:
                return provider.get('id')
                
        return "Provider not found"
        
    except Exception as e:
        return f"Error: {str(e)}"

# تجربة دالة البحث (هنجيب ID شركة أورانج من قسم الموبايل)
print("Orange ID:", get_provider('', 'Mobile', 'Orange'))
print("Vodafone ID:", get_provider('', 'Mobile', 'Vodafone'))
print("WE ID:", get_provider('', 'Mobile', 'WE'))
print("Etisalat ID:", get_provider('', 'Mobile', 'Etisalat'))