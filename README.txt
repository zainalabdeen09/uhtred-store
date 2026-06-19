=================================
نشر المتجر على PythonAnywhere
=================================

الخطوة 1: رفع الملفات لـ GitHub
----------------------------------
1. افتح https://github.com/za_c10/uhtred-store
2. اضغط "Add file" ← "Upload files"
3. اسحب كل الملفات من هذا المجلد (الـ zip) وأفلتها
4. اكتب commit message: "Initial deploy" واضغط Commit

الخطوة 2: إنشاء حساب PythonAnywhere
----------------------------------
1. افتح https://www.pythonanywhere.com/registration/register/start/
2. سجل حساب (اسم المستخدم + بريد + كلمة سر)
3. افتح بريدك الإلكتروني وفعل الحساب

الخطوة 3: ربط GitHub
----------------------------------
1. بعد ما تدخل PythonAnywhere، اضغط "Dashboard"
2. روح لـ "Consoles" وابدأ "Bash" console
3. اكتب: git clone https://github.com/za_c10/uhtred-store

الخطوة 4: إعداد البيئة
----------------------------------
في الـ Bash console اكتب:

cd uhtred-store
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

الخطوة 5: إنشاء ملف .env
----------------------------------
في الـ Bash console اكتب:

nano .env

وحط داخله:
BOT_TOKEN=رقم_توكن_البوت
CHANNEL_ID=رقم_القناة
BASE_URL=https://za_c10.pythonanywhere.com

(استبدل za_c10 باسم المستخدم حقك)
اضغط Ctrl+X ثم Y ثم Enter

الخطوة 6: إعداد Web App
----------------------------------
1. روح لـ "Web" من القائمة
2. اضغط "Add a new web app"
3. اختر "Flask" ثم "Python 3.10"
4. في "Source code": /home/za_c10/uhtred-store (غير za_c10 لاسم مستخدمك)
5. في "Working directory": /home/za_c10/uhtred-store
6. في "WSGI configuration file": افتح الملف
7. امسح كلشي وخلي هالسطر فقط:
   import sys; sys.path.insert(0, '/home/za_c10/uhtred-store')
   from app import app as application
8. اضغط Save

الخطوة 7: تفعيل الموقع
----------------------------------
1. روح لـ "Web" صفحة
2. تحت "Virtualenv" اكتب: /home/za_c10/uhtred-store/venv
3. اضغط "Reload za_c10.pythonanywhere.com"

الخطوة 8: ربط البوت (webhook)
----------------------------------
بعد ما الموقع يشتغل، في Bash console اكتب:

cd uhtred-store
source venv/bin/activate
python setup_webhook.py BOT_TOKEN https://za_c10.pythonanywhere.com

(استبدل BOT_TOKEN بالتوكن الحقيقي)

------------------------------------------------
بعدها المتجر شغال 24 ساعة على:
https://za_c10.pythonanywhere.com
والبوت يشتغل عبر webhook (بدون ما تحتاج تشغل bot.py)
------------------------------------------------
