# نقشه روابط و مشکلات شِما

منبع حقیقت: `database/flight_reservation_complete_v2.sql` (بدون تغییر).

## روابط (بررسی‌شده)

| از | به | نوع |
|---|---|---|
| Aircraft.AirlineID | Airline | N:1 |
| Seat.AircraftID | Aircraft | N:1، کلید اصلی `(AircraftID, SeatNumber)` |
| Flight.AircraftID | Aircraft | N:1 |
| Flight.DepartureAirportID / ArrivalAirportID | Airport | N:1، `CHECK` متفاوت بودن |
| Booking.CustomerID | Customer | N:1 |
| Payment.BookingID | Booking | N:1 |
| OnlinePayment.PaymentID / CashPayment.PaymentID | Payment | 1:1 (زیرنوع) |
| Ticket.BookingID / PassengerID | Booking / Passenger | N:1 |
| Ticket.(FlightID, AircraftID) | Flight | ترکیبی |
| Ticket.(AircraftID, SeatNumber) | Seat | ترکیبی |
| Ticket.(FlightID, SeatNumber) | — | UNIQUE |

جدول‌های جدید: جدول‌های `auth_*`، `django_session`، `django_content_type`، `django_migrations` و `CustomerProfile` (اتصال User به Customer).

## مشکلات و نحوه برخورد

| مشکل | برخورد |
|---|---|
| ستون‌های FK در Ticket مقدار NULL می‌پذیرند؛ با `AircraftID = NULL` صندلی ناموجود درج می‌شود (آزمایش شد) | `booking.services` همه مقادیر را الزامی و اعتبارسنجی می‌کند. درج مستقیم SQL همچنان محافظت نمی‌شود |
| `inspectdb` دو FK ترکیبی Ticket را اشتباه می‌سازد | مدل دستی اصلاح شد (`core/models.py`)، با `managed=False` |
| Q1 گزارش شهر را `تهران` نوشته اما داده `Tehran` است | از `Tehran` استفاده شد |
| عنوان Q15 «تسویه آنلاین» است اما عبارت جبری فقط «حداقل یک پرداخت آنلاین» را می‌سنجد | مطابق عبارت جبری پیاده شد |
| فایل xlsx کلاس‌ها را Economy/Business نوشته اما داده First هم دارد | هر سه کلاس پشتیبانی می‌شود |
| قیمت بلیت‌های نمونه از فرمول ×1.8 و ×2.5 پیروی نمی‌کند | داده نمونه دست نخورد؛ فرمول فقط برای رزرو جدید است |
| تطابق زیرنوع پرداخت، Capacity، مقادیر Status و ترتیب زمان پرواز در دیتابیس اجبار نشده | لایه service برای داده جدید رعایت می‌کند |
| `Passenger.NationalID` یکتا نیست | ردیف مسافر فقط در تطابق کامل هویت دوباره استفاده می‌شود |
| ستون Currency وجود ندارد | مبالغ با «واحد» نمایش داده می‌شوند |
