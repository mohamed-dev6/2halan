import sys
sys.path.append("d:/Bot_halan")

import requests
import json

#Mobile-Internet-Landline
def get_categories(token, action):
    url = "https://api.halan.io/bill_payment/v1/bill_services_categories"
    headers = {
        "Authorization": "Bearer eyJhbGciOiJIUzUxMiIsInR5cCI6IkpXVCJ9.eyJTZXNzaW9uSWQiOiIwMTllODg2YS0wM2EyLTdiNTQtOTMyYS0zNDdmZjI1YjhkMjQiLCJQbGF0Zm9ybSI6IkFORFJPSUQiLCJQcm9maWxlVHlwZSI6IkhBTEFOX1VTRVJfUFJPRklMRSIsIlZlcnNpb24iOiIxLjAiLCJpc3MiOiJoYWxhbi5pbyIsInN1YiI6IjY4MWI2YjExYjM5ZjE5NzYwNDA4OTFhMiIsImF1ZCI6WyJhdXRob3JpemF0aW9uIl0sImV4cCI6MTgxMTk0MTEwOSwiaWF0IjoxNzgwNDA1MTA5fQ.PoEoNsuFjbyYC_zKtxKHf7vVHLZNRj7zT0f45nLr2IGiehevBgG2GDQsqOdTt_o-LaIpxJFrYtRTTc-S6iWg4w",
        "selectedCountry": "",
        "storeVersion": "6.3.25",
        "language": "en",
        "version": "36400112",
        "device": "phablet;vivo;V2507;Android;15;vivo;ar;10800;1780404985;36400112;00000000-0000-0000-0000-000000000000",
        "lat": "30.915193557739258",
        "long": "30.754322052001953",
        "Host": "api.halan.io",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
        "User-Agent": "okhttp/4.12.0",
    }
    
    response = requests.get(url, headers=headers)
    
    try:
        data = response.json()
        categories = data['data']['categoriesEnvelope'][0]['categories']
        for category in categories:
            if category.get('categoryName') == action:
                return category.get('categoryId')
                
        return "Action not found"
        
    except Exception as e:
        return f"Error: {str(e)}"