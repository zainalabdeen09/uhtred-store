import os, requests, sys

BOT_TOKEN = ""
if len(sys.argv) > 1:
    BOT_TOKEN = sys.argv[1]
else:
    BOT_TOKEN = input("BOT_TOKEN: ")

URL = ""
if len(sys.argv) > 2:
    URL = sys.argv[2]
else:
    URL = input("PythonAnywhere URL (مثال: https://za_c10.pythonanywhere.com): ")

WEBHOOK_URL = URL.rstrip("/") + "/webhook"
r = requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook?url={WEBHOOK_URL}")
print(r.json())
