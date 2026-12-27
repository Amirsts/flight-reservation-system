# سیستم رزرو بلیت هواپیما

Django 5.2 LTS، MySQL 8.0، Django Templates و Bootstrap 5 RTL (داخل پروژه).

> **هشدار:** اجرای دوباره فایل SQL جدول‌های پروژه را `DROP` می‌کند و همه رزروهای جدید پاک می‌شوند. آن را فقط بار اول اجرا کنید. برای شروع از صفر، کل دیتابیس را حذف کنید (بخش «بازنشانی»)؛ اجرای تنهای فایل SQL باعث می‌شود حساب‌های کاربری به مشتریان اشتباه متصل بمانند.

## نصب (Ubuntu 24.04)

دستورها را به ترتیب اجرا کنید.

```bash
sudo apt update
sudo apt install -y python3-venv python3-dev build-essential pkg-config libmysqlclient-dev mysql-server unzip
sudo systemctl start mysql
unzip flight-reservation-system.zip
cd flight-reservation-system
```

فقط بار اول، دیتابیس را وارد کنید (اگر دیتابیس `flight_reservation` را از قبل دارید، این دستور را **اجرا نکنید**):

```bash
sudo mysql < database/flight_reservation_complete_v2.sql
```

کاربر دیتابیس بسازید (`CHANGE_ME` را با رمز دلخواه جایگزین کنید):

```bash
sudo mysql <<'SQL'
CREATE USER IF NOT EXISTS 'frs_app'@'localhost' IDENTIFIED BY 'CHANGE_ME';
GRANT ALL PRIVILEGES ON flight_reservation.* TO 'frs_app'@'localhost';
GRANT ALL PRIVILEGES ON `test\_flight\_reservation`.* TO 'frs_app'@'localhost';
SQL
```

محیط پایتون و تنظیمات:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python3 -c "import secrets; print(secrets.token_urlsafe(50))"
nano .env
```

در `.env` خروجی دستور بالا را در `DJANGO_SECRET_KEY` و رمز دیتابیس را در `DB_PASSWORD` بگذارید.

```bash
python manage.py migrate
python manage.py create_demo_users
python manage.py runserver
```

سپس `http://127.0.0.1:8000` را باز کنید. `migrate` فقط جدول‌های Django و `CustomerProfile` را می‌سازد.

## حساب‌های نمایشی

`create_demo_users` رمز دو حساب را از شما می‌پرسد (حداقل ۸ کاراکتر، غیرساده):

| کاربر | نقش |
|---|---|
| `demo_staff` | کارمند: پروازها، رزروها، پرداخت حضوری، گزارش‌ها |
| `demo_customer` | مشتری متصل به Customer شماره ۱ (دارای رزرو نمونه) |

## سناریوی کوتاه ارائه

1. با `demo_customer` وارد شوید. پرواز از Tehran (IKA) به Dubai در `2027-01-10` را جستجو کنید (IR101).
2. «رزرو این پرواز» را بزنید، دو مسافر وارد کنید و دو صندلی آزاد (یکی Business مثل 1C و یکی Economy مثل 5A) انتخاب کنید. قیمت‌ها 450 و 250 است.
3. «پرداخت آنلاین» را بزنید؛ وضعیت `Confirmed` و کد تراکنش نمایش داده می‌شود.
4. رزرو دومی بسازید و پرداخت نکنید. خارج شوید و با `demo_staff` در «همه رزروها» برای آن پرداخت حضوری ثبت کنید.
5. دوباره مشتری شوید و رزرو دوم را لغو کنید؛ صندلی در نقشه آزاد می‌شود. (رزروهای نمونه 1 تا 14 را لغو نکنید.)
6. با `demo_staff` در «گزارش‌ها»، Q1 و Q12 (با `IR`) و Q15 را اجرا کنید و خط «ORM با SQL معادل یکسان است» را نشان دهید.

**تاریخ ارائه:** پروازهای نمونه از ۱۰ تا ۲۹ ژانویه ۲۰۲۷ هستند و پس از حرکت قابل رزرو نیستند. در آن صورت ابتدا از «مدیریت پروازها» پرواز جدیدی با تاریخ آینده بسازید.

## تست‌ها

```bash
python manage.py test
```

تست‌ها دیتابیس جداگانه `test_flight_reservation` می‌سازند، فایل SQL دست‌نخورده را در حافظه خوانده و در آن بارگذاری می‌کنند (دستورهای `CREATE DATABASE`/`USE` رد می‌شوند) و در پایان حذفش می‌کنند. زمان «اکنون» در تست‌ها ۲۵ دسامبر ۲۰۲۶ ثابت است.

## بازنشانی کامل (همه داده‌ها و کاربران حذف می‌شود)

```bash
sudo mysql -e "DROP DATABASE flight_reservation"
sudo mysql < database/flight_reservation_complete_v2.sql
python manage.py migrate
python manage.py create_demo_users
```

## Git

```bash
git init
git add .
git status
git commit -m "Flight reservation system"
```

`.env` در `.gitignore` است؛ پیش از commit در خروجی `git status` مطمئن شوید دیده نمی‌شود.

## محدودیت‌ها
- درگاه پرداخت شبیه‌سازی است و بازپرداخت وجود ندارد.
- رزرو `Pending` منقضی نمی‌شود و تا لغو، صندلی را نگه می‌دارد (ستونی برای مهلت وجود ندارد).
- محدودیت تعداد تلاش ورود پیاده نشده است.
- تنظیمات برای نمایش محلی است (`runserver`)، نه استقرار عمومی.
- تقویم میلادی و زمان‌ها UTC هستند.

مستندات بیشتر: `docs/DATABASE.md`، `docs/ARCHITECTURE.md`، `PROGRESS.md`.
