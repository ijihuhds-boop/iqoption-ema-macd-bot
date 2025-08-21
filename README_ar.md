
# بوت IQ Option — EMA + MACD (1 دقيقة) مع جدولة مسقط
> ⚠️ تحذير مهم: التداول على IQ Option (خاصة الخيارات) عالي المخاطر. هذا الكود تعليمي فقط.
> يستخدم مكتبة **غير رسمية** (`iqoptionapi`). قد يخالف شروط المنصة. استخدم على **PRACTICE** أولًا وعلى مسؤوليتك.

## ماذا يفعل هذا البوت؟
- يجلب EUR/USD دقيقة بدقيقة من **Yahoo Finance** (`yfinance`).
- يحسب **EMA** السريع/البطيء و**MACD** (`pandas_ta`).
- يرسل **تنبيهات تيليجرام** (اختياري).
- *اختياري*: ينفّذ صفقة **CALL/PUT** على IQ Option لمدّة محددة (افتراضي 1 دقيقة).
- يعمل تلقائيًا فقط ضمن **الإثنين–الجمعة 08:00–22:00 بتوقيت مسقط** (يمكن تغييرها).
- يمنع تكرار الصفقة على نفس الشمعة.

## التثبيت والتشغيل
```bash
pip install -r requirements.txt
cp .env.example .env
# عدّل .env (إيميل/كلمة مرور IQ Option، وضع PRACTICE، مفاتيح تيليجرام إن وجدت)
python bot.py
```

## ضبط `.env`
```
# IQ Option
IQ_EMAIL=example@mail.com
IQ_PASSWORD=ضع_كلمة_المرور
IQ_BALANCE=PRACTICE   # PRACTICE أو REAL
EXECUTE_TRADES=false  # true للتنفيذ; false للتنبيهات فقط
ORDER_AMOUNT=1        # قيمة الصفقة (عملة الحساب)
ORDER_DURATION_MIN=1  # مدة الخيار بالدقائق (1 أو 3 أو 5...)

# مؤشرات وفاصل
TIMEFRAME_MINUTES=1
EMA_FAST=12
EMA_SLOW=26
MACD_FAST=12
MACD_SLOW=26
MACD_SIGNAL=9
POLL_SECONDS=20

# جدولة ومسقط
TZ=Asia/Muscat
ACTIVE_DAYS=Mon-Fri
ACTIVE_START_HOUR=8
ACTIVE_END_HOUR=22

# تيليجرام (اختياري)
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
LANG=ar  # ar أو en
```

## المنطق
- **شراء (CALL)**: تقاطع EMA السريع أعلى البطيء + MACD > Signal عند إغلاق الشمعة.
- **بيع (PUT)**: تقاطع EMA السريع أسفل البطيء + MACD < Signal عند إغلاق الشمعة.

> ملاحظات:
> - بيانات Yahoo قد تتأخر قليلًا؛ لذلك هذا البوت للتعليم/التنبيه.
> - التنفيذ على IQ Option عبر API غير رسمي؛ قد يتوقف أو يرفض الاتصال في أي وقت.
> - ابدأ بـ **PRACTICE**، ولا تفعّل التنفيذ الحقيقي إلا بعد اختبار كافٍ.
