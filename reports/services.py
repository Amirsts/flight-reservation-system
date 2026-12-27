from datetime import datetime, timezone

from django.db import connection

from core.models import Airline, Airport

from . import queries
from .sql import SQL

C = ["شناسه مشتری", "نام", "نام خانوادگی"]
P = ["شناسه مسافر", "نام", "نام خانوادگی"]

# number: (title, columns, parameter names)
REPORTS = {
    1: ("مشتریانی که رزرو آن‌ها پروازی به مقصد تهران دارد", C + ["ایمیل", "تاریخ رزرو", "پرواز"], ()),
    2: ("مسافران پروازهای بین‌المللی", P + ["پرواز", "ایرلاین", "مبدأ", "مقصد"], ()),
    3: ("پروازهای یک ایرلاین از یک شهر", ["شناسه", "پرواز", "حرکت", "رسیدن", "مدل", "ایرلاین", "مبدأ"],
        ("airline_code", "origin_city")),
    4: ("مشتریان و رزروهای دارای پرداخت آنلاین",
        C + ["رزرو", "تاریخ رزرو", "پرداخت", "مبلغ", "تاریخ پرداخت", "درگاه", "کد تراکنش"], ()),
    5: ("مسافرانِ رزروهای دارای پرداخت حضوری",
        P + ["بلیت", "رزرو", "تاریخ رزرو", "مبلغ", "تاریخ پرداخت", "رسید", "آژانس"], ()),
    6: ("مشتریان با پرداخت آنلاین و بدون پرداخت حضوری", C, ()),
    7: ("جفت پروازهای با هواپیمای مشترک", ["پرواز اول", "پرواز دوم", "مدل", "ایرلاین"], ()),
    8: ("جفت پروازهای رفت و برگشت", ["رفت", "برگشت", "مبدأ", "مقصد"], ()),
    9: ("مشتریان بدون هیچ بلیت", C, ()),
    10: ("پروازهای دارای صندلی بیزینس", ["شناسه", "پرواز", "حرکت", "رسیدن", "مدل", "ظرفیت"], ()),
    11: ("بلیت بیزینس گران‌تر از قیمت پایه", P + ["پرواز", "صندلی", "قیمت", "قیمت پایه"], ()),
    12: ("مسافرانی که برای همه پروازهای یک ایرلاین بلیت دارند", P, ("airline_code",)),
    13: ("ایرلاین‌ها و هواپیماهای پروازکننده به یک کشور", ["ایرلاین", "کد", "مدل", "ظرفیت"], ("country",)),
    14: ("مشتریان دارای پرداخت آنلاین یا حضوری", C, ()),
    15: ("مسافران یک کشور مقصد با رزرو پرداخت آنلاین", P + ["رزرو"], ("country",)),
}
PARAM_LABELS = {"airline_code": "ایرلاین", "origin_city": "شهر مبدأ", "country": "کشور مقصد"}


def parameter_choices(name):
    if name == "airline_code":
        return list(Airline.objects.exclude(code=None).order_by("code").values_list("code", "name"))
    field = "city" if name == "origin_city" else "country"
    values = Airport.objects.exclude(**{field: None}).order_by(field).values_list(field, flat=True).distinct()
    return [(v, v) for v in values]


def run_orm(number, params):
    return getattr(queries, f"q{number}")(**params)


def run_sql(number, params):
    with connection.cursor() as cursor:
        # Q7/Q8 etc. take no parameters; passing None keeps literal SQL untouched.
        cursor.execute(SQL[number], params or None)
        rows = cursor.fetchall()
    # The raw cursor returns naive UTC datetimes; make them comparable with ORM values.
    return [tuple(v.replace(tzinfo=timezone.utc) if isinstance(v, datetime) else v for v in row)
            for row in rows]


def same_result(a, b):
    return sorted(a, key=repr) == sorted(b, key=repr)
