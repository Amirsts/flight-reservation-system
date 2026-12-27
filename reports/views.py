from django import forms
from django.http import Http404
from django.shortcuts import render

from booking.forms import BootstrapMixin
from staffarea.decorators import staff_required

from . import services
from .sql import SQL


@staff_required
def index(request):
    return render(request, "reports/index.html", {"reports": services.REPORTS.items()})


@staff_required
def detail(request, number):
    if number not in services.REPORTS:
        raise Http404
    title, columns, names = services.REPORTS[number]
    fields = {n: forms.ChoiceField(label=services.PARAM_LABELS[n], choices=services.parameter_choices(n))
              for n in names}
    form_class = type("ParameterForm", (BootstrapMixin, forms.Form), fields)
    form = form_class(request.GET or None) if names else None

    context = {"number": number, "title": title, "columns": columns, "form": form, "sql": SQL[number]}
    if form is None or form.is_valid():
        params = form.cleaned_data if form else {}
        rows = services.run_orm(number, params)
        context.update(rows=rows, ran=True,
                       matches=services.same_result(rows, services.run_sql(number, params)))
        if number == 12 and not services.queries.target_flights(params["airline_code"]).exists():
            context["note"] = "این ایرلاین پروازی ندارد؛ در تقسیم رابطه‌ای همه مسافران دارای بلیت برمی‌گردند."
    return render(request, "reports/detail.html", context)
