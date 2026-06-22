from flask import Flask, request, render_template_string
from telethon import TelegramClient
from telethon.sessions import StringSession
import asyncio

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html dir="rtl">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>استخراج الجلسة</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Segoe UI',Tahoma;background:linear-gradient(135deg,#0f2027,#203a43,#2c5364);min-height:100vh;display:flex;justify-content:center;align-items:center;padding:10px}
.card{background:rgba(255,255,255,0.95);border-radius:20px;padding:25px;width:100%;max-width:400px;box-shadow:0 15px 35px rgba(0,0,0,0.3)}
h2{color:#1e3c72;text-align:center;margin-bottom:20px}
label{font-weight:bold;color:#333;display:block;margin-bottom:5px}
input{width:100%;padding:12px;border:2px solid #ddd;border-radius:10px;font-size:16px;margin-bottom:15px}
.btn{background:linear-gradient(135deg,#667eea,#764ba2);color:white;border:none;padding:14px;width:100%;border-radius:10px;font-size:18px;font-weight:bold;cursor:pointer}
.error{color:#e74c3c;text-align:center;margin:10px 0}
textarea{width:100%;height:100px;padding:10px;border:2px solid #ddd;border-radius:10px;font-size:14px;resize:vertical}
</style>
</head>
<body><div class="card">
<h2>🔐 استخراج الجلسة</h2>
<form method="POST" action="/send_code">
<label>API ID:</label><input type="number" name="api_id" required>
<label>API Hash:</label><input type="text" name="api_hash" required>
<label>رقم الهاتف:</label><input type="text" name="phone" placeholder="+9647712345678" required>
<button class="btn" type="submit">إرسال رمز التحقق</button>
</form>
<p class="error">{% if error %}{{ error }}{% endif %}</p>
</div></body></html>
"""

@app.route('/', methods=['GET'])
def index():
    return render_template_string(HTML, error=None)

@app.route('/send_code', methods=['POST'])
def send_code():
    api_id = request.form['api_id']
    api_hash = request.form['api_hash']
    phone = request.form['phone']
    try:
        api_id = int(api_id)
    except:
        return render_template_string(HTML, error="api_id يجب أن يكون رقماً")
    try:
        client = TelegramClient(StringSession(), api_id, api_hash)
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(client.connect())
        if loop.run_until_complete(client.is_user_authorized()):
            loop.run_until_complete(client.disconnect())
            return render_template_string(HTML, error="الحساب مسجل مسبقاً")
        sent = loop.run_until_complete(client.send_code_request(phone))
        # صفحة إدخال الرمز
        return f"""
        <html dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>{HTML[HTML.find('<style>')+7:HTML.find('</style>')]}</style></head>
        <body><div class="card">
        <h2>📱 أدخل رمز التحقق</h2>
        <form method="POST" action="/verify">
        <input type="hidden" name="api_id" value="{api_id}">
        <input type="hidden" name="api_hash" value="{api_hash}">
        <input type="hidden" name="phone" value="{phone}">
        <input type="hidden" name="phone_code_hash" value="{sent.phone_code_hash}">
        <label>رمز التحقق:</label><input type="text" name="code" required>
        <label>كلمة المرور (إن وجدت):</label><input type="password" name="password">
        <button class="btn" type="submit">تسجيل الدخول</button>
        </form></div></body></html>
        """
    except Exception as e:
        return render_template_string(HTML, error=str(e))

@app.route('/verify', methods=['POST'])
def verify():
    api_id = int(request.form['api_id'])
    api_hash = request.form['api_hash']
    phone = request.form['phone']
    phone_code_hash = request.form['phone_code_hash']
    code = request.form['code']
    password = request.form.get('password')
    try:
        client = TelegramClient(StringSession(), api_id, api_hash)
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(client.connect())
        try:
            loop.run_until_complete(client.sign_in(phone=phone, code=code, phone_code_hash=phone_code_hash))
        except Exception as e:
            if 'password' in str(e).lower() and password:
                loop.run_until_complete(client.sign_in(password=password))
            else:
                raise e
        session_str = client.session.save()
        loop.run_until_complete(client.disconnect())
        return f"""
        <html dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>{HTML[HTML.find('<style>')+7:HTML.find('</style>')]}</style></head>
        <body><div class="card">
        <h2>✅ تم بنجاح</h2>
        <textarea readonly>{session_str}</textarea>
        <p style="text-align:center">انسخ النص وأرسله إلى البوت</p>
        </div></body></html>
        """
    except Exception as e:
        return f"<p style='color:red'>خطأ: {e}</p>"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)