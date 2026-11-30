import base64
from concurrent.futures import ThreadPoolExecutor
import threading
import xml.etree.ElementTree as ET
import requests

email = "abdo10nasser15@gmail.com"
password = "Aa@123458Amll"

headers = {
    "applicationVersion": "2",
    "applicationName": "MAB",
    "Accept": "text/xml",
    "Language": "ar",
    "APP-BuildNumber": "10777",
    "APP-Version": "37.4.0",
    "OS-Type": "Android",
    "OS-Version": "16",
    "APP-STORE": "GOOGLE",
    "C-Type": "Unknown",
    "Is-Corporate": "false",
    "Content-Type": "text/xml; charset=UTF-8",
    "Host": "mab.etisalat.com.eg:11003",
    "Connection": "Keep-Alive",
    "Accept-Encoding": "gzip",
    "User-Agent": "okhttp/5.0.0-alpha.11",
}


def login(email, password):
    credentials = f"{email}:{password}"
    encoded = base64.b64encode(credentials.encode("utf-8")).decode("utf-8")

    url = "https://mab.etisalat.com.eg:11003/Saytar/rest/authentication/loginWithPlan"

    login_headers = {
        **headers,
        "Authorization": f"Basic {encoded}",
    }

    xml_data = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<loginRequest>
    <deviceId>b9ed4b234317952d</deviceId>
    <firstLoginAttempt>true</firstLoginAttempt>
    <modelType>25098RA98G</modelType>
    <osVersion>16</osVersion>
    <platform>Android</platform>
    <udid>b9ed4b234317952d</udid>
</loginRequest>"""

    response = requests.post(url, headers=login_headers, data=xml_data, timeout=25)

    token = response.headers.get("auth")
    cookie = response.cookies.get("JSESSIONID")

    number = None
    try:
        root = ET.fromstring(response.text)
        dial_el = root.find("dial")
        if dial_el is not None and dial_el.text:
            number = dial_el.text.strip()
    except ET.ParseError:
        pass

    return {
        "token": token,
        "cookie": cookie,
        "number": number,
    }


def sub_bundle(id_bundle, token, cookie, subscriber_number, barrier=None):
    url = "https://mab.etisalat.com.eg:11003/Saytar/rest/digitalIncentive/submitOrderV2"

    sub_headers = {
        **headers,
        "Cookie": f"JSESSIONID={cookie}",
        "auth": token if str(token).lower().startswith("bearer ") else f"Bearer {token}",
        "headerSignature": "7b5ed78d151b43d473ccbf932fb9afca519b1e3d0f7e9223393a06f0a9ff32d4e9f25f290616113a3db0c689f8e3fa7539eae87cd0d11a9caa6672e440c2a7cb",
        "urlSignature": "e624a23e2860d2b607afea9d5da0a30c6f32cfff47a5723115660c5cdab590b0c1a980eaa9e0c0f9dcf49777a4696d9214f45f9c741e3cd9d830f1c08d4f2e6d",
        "bodySignature": "906dc2e52a971b4a8748f6c2ae899cd626f67483df7636fa70a4bcf7609df161edb5ae80aaf589f26df8b81fb1439a4063d9c9cb907d3027bd664d2df687d82e",
    }

    xml_data = (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>"
        "<digitalincentiveSubmitOrderRequest>"
        "<operation>ACTIVATE_MIGRATE</operation>"
        "<parameterList />"
        f"<productId>{id_bundle}</productId>"
        f"<subscriberNumber>{subscriber_number}</subscriberNumber>"
        "</digitalincentiveSubmitOrderRequest>"
    )

    if barrier is not None:
        barrier.wait()

    response = requests.post(url, headers=sub_headers, data=xml_data, timeout=25)
    return response

if __name__ == "__main__":
    data = login(email, password)
    print("Login:", {"has_token": bool(data["token"]), "cookie": data["cookie"], "number": data["number"]})

    if not data["token"] or not data["number"]:
        print("❌ فشل تسجيل الدخول أو استخراج الرقم.")
    else:
        bundles = ["YOUDA_BUNDLE_10", "YOUDA_BUNDLE_1"]
        barrier = threading.Barrier(len(bundles))

        def _run(bundle_id):
            res = sub_bundle(bundle_id, data["token"], data["cookie"], data["number"], barrier=barrier)
            return bundle_id, res.status_code, res.text

        with ThreadPoolExecutor(max_workers=len(bundles)) as ex:
            for bundle_id, status_code, text in ex.map(_run, bundles):
                print(f"[{bundle_id}] {status_code}: {text}")
