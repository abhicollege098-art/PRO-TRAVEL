from decimal import Decimal, ROUND_HALF_UP
from functools import wraps
from calendar import monthrange
from itertools import groupby
from datetime import date
from math import asin, cos, radians, sin, sqrt
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (
    KERALA_LOCATION_GROUPS,
    AgencySignUpForm,
    BookingForm,
    CustomerSignUpForm,
    CustomTourRequestForm,
    LocalProviderSignUpForm,
    ProviderQuoteForm,
    TourPackageForm,
    TourPlannerForm,
)
from .models import (
    Agency, Booking, CustomTourRequest, EMIPlan, GroupContribution, LocalProvider,
    Payment, ProviderQuote, TourPackage,
)


def _public_packages():
    return TourPackage.objects.filter(is_active=True).filter(
        Q(agency__approved=True) | Q(local_provider__approved=True)
    )


def _filter_group_budget(packages, persons, minimum, maximum):
    tier_field = {2: "price_for_2", 4: "price_for_4", 6: "price_for_6"}.get(persons)
    if tier_field:
        tier_filter = Q(**{f"{tier_field}__isnull": False})
        if minimum:
            tier_filter &= Q(**{f"{tier_field}__gte": Decimal(minimum)})
        if maximum:
            tier_filter &= Q(**{f"{tier_field}__lte": Decimal(maximum)})
        fallback_filter = Q(**{f"{tier_field}__isnull": True})
    else:
        tier_filter = Q()
        fallback_filter = Q()
    if minimum:
        fallback_filter &= Q(price_per_person__gte=Decimal(minimum) / persons)
    if maximum:
        fallback_filter &= Q(price_per_person__lte=Decimal(maximum) / persons)
    return packages.filter(tier_filter | fallback_filter)


def home(request):
    packages = _public_packages().select_related("agency", "local_provider")[:3]
    return render(request, "tours/home.html", {"packages": packages})


def search_tours(request):
    packages = _public_packages()
    destination = request.GET.get("destination", "").strip()
    persons = request.GET.get("persons", "2")
    travel_date = request.GET.get("travel_date", "")
    minimum = request.GET.get("min_budget", "")
    maximum = request.GET.get("max_budget", "")
    if destination:
        packages = packages.filter(destination__icontains=destination)
    try:
        traveller_count = max(1, int(persons))
    except (TypeError, ValueError):
        traveller_count = 2
    try:
        if minimum or maximum:
            packages = _filter_group_budget(packages, traveller_count, minimum, maximum)
    except (ArithmeticError, ValueError):
        messages.warning(request, "Enter a valid budget amount to filter tours.")
    packages = list(packages.select_related("agency", "local_provider"))
    for package in packages:
        package.selected_group_price = package.group_price(traveller_count)
    return render(request, "tours/package_list.html", {
        "packages": packages, "destination": destination,
        "persons": traveller_count, "min_budget": minimum, "max_budget": maximum,
        "travel_date": travel_date,
    })


def local_tour_portal(request):
    packages_query = _public_packages().select_related("agency", "local_provider")
    locations = list(
        packages_query.order_by("destination").values_list("destination", flat=True).distinct()
    )
    location = request.GET.get("location", "").strip()
    if location:
        packages_query = packages_query.filter(destination__iexact=location)

    packages = list(packages_query)
    packages.sort(key=lambda package: (
        package.destination.casefold(), package.provider_name.casefold(), package.price_per_person,
    ))
    location_groups = []
    for _, grouped_packages in groupby(packages, key=lambda package: package.destination.casefold()):
        destination_packages = list(grouped_packages)
        agency_groups = []
        for _, agency_packages in groupby(
            destination_packages,
            key=lambda package: (
                "local" if package.local_provider_id else "agency",
                package.local_provider_id or package.agency_id,
            ),
        ):
            agency_packages = list(agency_packages)
            agency_groups.append({
                "agency": agency_packages[0].local_provider or agency_packages[0].agency,
                "packages": agency_packages,
            })
        location_groups.append({
            "name": destination_packages[0].destination,
            "agencies": agency_groups,
            "package_count": len(destination_packages),
        })

    return render(request, "tours/local_tours.html", {
        "locations": locations,
        "selected_location": location,
        "location_groups": location_groups,
        "package_count": len(packages),
    })


def package_detail(request, pk):
    package = get_object_or_404(
        _public_packages().select_related("agency", "local_provider"), pk=pk,
    )
    return render(request, "tours/package_detail.html", {"package": package, "travel_date": request.GET.get("travel_date", "")})


def compare_tours(request):
    ids = request.GET.getlist("id")
    packages = _public_packages().filter(pk__in=ids).select_related("agency", "local_provider")[:3]
    cheapest = min(packages, key=lambda package: package.price_per_person, default=None)
    return render(request, "tours/compare.html", {"packages": packages, "best_deal_id": cheapest.pk if cheapest else None})


def emi_calculator(request):
    return render(request, "tours/emi_calculator.html")


def _points_balance(user):
    bookings = Booking.objects.filter(customer=user, status="confirmed")
    earned = sum(bookings.values_list("reward_points", flat=True))
    redeemed = sum(bookings.values_list("points_redeemed", flat=True))
    return max(0, earned - redeemed)


def _month_offset(value, offset):
    month_index = value.month - 1 + offset
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    return date(year, month, min(value.day, monthrange(year, month)[1]))


def _route_distance(first, second):
    earth_radius_km = 6371
    lat1, lat2 = radians(first["latitude"]), radians(second["latitude"])
    delta_lat = lat2 - lat1
    delta_lon = radians(second["longitude"] - first["longitude"])
    distance = sin(delta_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    return 2 * earth_radius_km * asin(sqrt(distance))


def plan_trip(request):
    form = TourPlannerForm(request.GET or None)
    selected_districts = request.GET.getlist("districts")
    selected_locations = request.GET.getlist("tourist_locations")
    context = {
        "form": form,
        "kerala_districts": [district for district, _locations in KERALA_LOCATION_GROUPS],
        "kerala_location_groups": [
            {
                "district": district,
                "locations": locations,
                "selected": district in selected_districts
                or any(location in selected_locations for location in locations),
            }
            for district, locations in KERALA_LOCATION_GROUPS
        ],
        "selected_districts": selected_districts,
        "selected_locations": selected_locations,
    }
    if not form.is_bound or not form.is_valid():
        return render(request, "tours/planner.html", context)

    data = form.cleaned_data
    destination = data["destination"].strip()
    districts = data["districts"]
    selected_locations = data["tourist_locations"]
    district_locations = {
        district: locations for district, locations in KERALA_LOCATION_GROUPS
    }
    location_districts = {
        location: district
        for district, locations in KERALA_LOCATION_GROUPS
        for location in locations
    }
    package_locations = set(selected_locations)
    for district in districts:
        package_locations.add(district)
        package_locations.update(district_locations[district])
    package_locations.update(location_districts[location] for location in selected_locations)

    people = data["persons"]
    total_budget = data["budget"]
    per_person_budget = total_budget / people
    packages = _filter_group_budget(
        _public_packages().filter(duration_days__lte=data["days"]),
        people,
        None,
        total_budget,
    ).select_related("agency", "local_provider")
    if package_locations or destination:
        location_filter = Q()
        for location in package_locations:
            location_filter |= Q(destination__iexact=location)
        if destination:
            location_filter |= Q(destination__icontains=destination)
        packages = packages.filter(location_filter)
    packages = list(packages[:6])
    for package in packages:
        package.planner_group_price = package.group_price(people)

    allocations = [
        ("Accommodation", Decimal("40")),
        ("Transportation", Decimal("25")),
        ("Food", Decimal("15")),
        ("Sightseeing", Decimal("15")),
        ("Other", Decimal("5")),
    ]
    budget_breakdown = [
        {"label": label, "percent": percent, "amount": (total_budget * percent / 100).quantize(Decimal("1"))}
        for label, percent in allocations
    ]

    month = data["travel_month"]
    if month in (6, 7, 8, 9):
        seasonal_note = "Monsoon months can bring heavy rain in parts of India. Check local advisories and keep plans flexible; this is seasonal guidance, not a forecast."
        seasonal_places = ["Munnar", "Wayanad", "Alleppey"]
    elif month in (10, 11, 12, 1, 2):
        seasonal_note = "These months are often more comfortable for many Indian destinations. Conditions vary by region; check a current forecast before travelling."
        seasonal_places = ["Kochi", "Alleppey", "Munnar", "Wayanad"]
    elif month in (3, 4, 5):
        seasonal_note = "Warmer months call for hydration and outdoor activities earlier in the day. Check local conditions before travelling."
        seasonal_places = ["Munnar", "Wayanad"]
    else:
        seasonal_note = "Select a travel month for general seasonal planning notes. No live weather service is connected."
        seasonal_places = []

    route = list(data["route_stops"])
    if route:
        ordered_route = [route.pop(0)]
        while route:
            nearest = min(route, key=lambda stop: _route_distance(ordered_route[-1], stop))
            ordered_route.append(nearest)
            route.remove(nearest)
        route_query = urlencode({
            "api": "1",
            "origin": f'{ordered_route[0]["latitude"]},{ordered_route[0]["longitude"]}',
            "destination": f'{ordered_route[-1]["latitude"]},{ordered_route[-1]["longitude"]}',
            "waypoints": "|".join(f'{stop["latitude"]},{stop["longitude"]}' for stop in ordered_route[1:-1]),
        })
        route_url = f"https://www.google.com/maps/dir/?{route_query}"
    else:
        ordered_route = []
        route_url = ""

    search_destination = (
        destination
        or (selected_locations[0] if selected_locations else "")
        or (districts[0] if districts else "")
        or (packages[0].destination if packages else "India")
    )
    seasonal_packages = _public_packages().filter(
        destination__in=seasonal_places,
    ).order_by("price_per_person")[:4] if seasonal_places else _public_packages().order_by(
        "price_per_person",
    )[:4]
    context.update({
        "planned": True,
        "packages": packages,
        "budget_breakdown": budget_breakdown,
        "total_budget": total_budget,
        "per_person_budget": per_person_budget,
        "travel_days": data["days"],
        "travellers": people,
        "selected_areas": selected_locations + districts,
        "seasonal_note": seasonal_note,
        "ordered_route": ordered_route,
        "route_url": route_url,
        "itinerary_days": range(1, data["days"] + 1),
        "preview_url": "https://www.google.com/maps/search/?" + urlencode({"api": "1", "query": f"{search_destination} street view 360"}),
        "hospital_url": "https://www.google.com/maps/search/?" + urlencode({"api": "1", "query": f"hospitals near {search_destination}"}),
        "suggested_destinations": seasonal_packages,
    })
    return render(request, "tours/planner.html", context)


def signup(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = CustomerSignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.email = form.cleaned_data["email"]
        user.first_name = form.cleaned_data["first_name"]
        user.save()
        login(request, user)
        messages.success(request, "Your account is ready. Start planning your next trip.")
        return redirect("home")
    return render(request, "tours/auth_form.html", {"form": form, "title": "Create your account", "submit_label": "Create account", "kind": "customer"})


def agency_signup(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = AgencySignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.email = form.cleaned_data["email"]
        user.save()
        Agency.objects.create(user=user, name=form.cleaned_data["name"], contact=form.cleaned_data["contact"])
        login(request, user)
        messages.info(request, "Agency account created. An admin must approve it before packages appear publicly.")
        return redirect("agency_dashboard")
    return render(request, "tours/auth_form.html", {"form": form, "title": "List your agency", "submit_label": "Register agency", "kind": "agency"})


def local_provider_signup(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = LocalProviderSignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.email = form.cleaned_data["email"]
        user.save()
        LocalProvider.objects.create(
            user=user,
            name=form.cleaned_data["name"],
            contact=form.cleaned_data["contact"],
            location=form.cleaned_data["location"],
        )
        login(request, user)
        messages.info(request, "Provider account created. An admin must approve it before listings are published.")
        return redirect("local_provider_dashboard")
    return render(request, "tours/auth_form.html", {
        "form": form, "title": "Register as a local tour provider",
        "submit_label": "Register provider", "kind": "local-provider",
    })


def agency_required(view_func):
    @login_required
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        try:
            agency = request.user.agency
        except Agency.DoesNotExist:
            messages.error(request, "This area is for registered travel agencies.")
            return redirect("home")
        return view_func(request, agency, *args, **kwargs)
    return wrapped


def local_provider_required(view_func):
    @login_required
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        try:
            provider = request.user.local_provider
        except LocalProvider.DoesNotExist:
            messages.error(request, "This area is for registered local tour providers.")
            return redirect("home")
        return view_func(request, provider, *args, **kwargs)
    return wrapped


@agency_required
def agency_dashboard(request, agency):
    packages = agency.packages.all()
    bookings = Booking.objects.filter(package__agency=agency).select_related("customer", "package")[:8]
    return render(request, "tours/agency_dashboard.html", {"agency": agency, "packages": packages, "bookings": bookings})


@agency_required
def package_create(request, agency):
    if not agency.approved:
        messages.error(request, "Your agency must be approved before adding packages.")
        return redirect("agency_dashboard")
    form = TourPackageForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        package = form.save(commit=False)
        package.agency = agency
        package.save()
        messages.success(request, "Tour package added.")
        return redirect("agency_dashboard")
    return render(request, "tours/package_form.html", {"form": form, "title": "Add a tour package"})


@agency_required
def package_edit(request, agency, pk):
    package = get_object_or_404(TourPackage, pk=pk, agency=agency)
    form = TourPackageForm(request.POST or None, request.FILES or None, instance=package)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Package updated.")
        return redirect("agency_dashboard")
    return render(request, "tours/package_form.html", {"form": form, "title": "Edit package"})


@agency_required
def package_delete(request, agency, pk):
    package = get_object_or_404(TourPackage, pk=pk, agency=agency)
    if request.method == "POST":
        package.delete()
        messages.success(request, "Package deleted.")
    return redirect("agency_dashboard")


@local_provider_required
def local_provider_dashboard(request, provider):
    packages = provider.packages.all()
    bookings = Booking.objects.filter(
        package__local_provider=provider,
    ).select_related("customer", "package").order_by("-created_at")[:8]
    requests = CustomTourRequest.objects.filter(status=CustomTourRequest.STATUS_OPEN)
    return render(request, "tours/local_provider_dashboard.html", {
        "provider": provider,
        "packages": packages,
        "bookings": bookings,
        "requests": requests,
    })


@local_provider_required
def local_provider_package_create(request, provider):
    if not provider.approved:
        messages.error(request, "Your provider account must be approved before adding packages.")
        return redirect("local_provider_dashboard")
    form = TourPackageForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        package = form.save(commit=False)
        package.local_provider = provider
        package.save()
        messages.success(request, "Local tour package added.")
        return redirect("local_provider_dashboard")
    return render(request, "tours/package_form.html", {
        "form": form, "title": "Add a local tour package", "dashboard_url": "local_provider_dashboard",
    })


@local_provider_required
def local_provider_package_edit(request, provider, pk):
    package = get_object_or_404(TourPackage, pk=pk, local_provider=provider)
    form = TourPackageForm(request.POST or None, request.FILES or None, instance=package)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Local package updated.")
        return redirect("local_provider_dashboard")
    return render(request, "tours/package_form.html", {
        "form": form, "title": "Edit local package", "dashboard_url": "local_provider_dashboard",
    })


@local_provider_required
def local_provider_package_delete(request, provider, pk):
    package = get_object_or_404(TourPackage, pk=pk, local_provider=provider)
    if request.method == "POST":
        package.delete()
        messages.success(request, "Local package deleted.")
    return redirect("local_provider_dashboard")


@login_required
def local_request_list(request):
    if hasattr(request.user, "local_provider"):
        requests = CustomTourRequest.objects.filter(status=CustomTourRequest.STATUS_OPEN).prefetch_related("quotes")
        return render(request, "tours/local_request_list.html", {
            "requests": requests, "provider_view": True,
        })
    requests = CustomTourRequest.objects.filter(customer=request.user).prefetch_related("quotes")
    return render(request, "tours/local_request_list.html", {"requests": requests})


@login_required
def local_request_create(request):
    if hasattr(request.user, "local_provider"):
        messages.error(request, "Local providers cannot create customer trip requests.")
        return redirect("local_provider_dashboard")
    form = CustomTourRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        tour_request = form.save(commit=False)
        tour_request.customer = request.user
        tour_request.save()
        messages.success(request, "Your trip request was shared with approved local providers.")
        return redirect("local_request_detail", pk=tour_request.pk)
    return render(request, "tours/local_request_form.html", {"form": form})


@login_required
def local_request_detail(request, pk):
    tour_request = get_object_or_404(
        CustomTourRequest.objects.prefetch_related("quotes__provider"),
        pk=pk, customer=request.user,
    )
    return render(request, "tours/local_request_detail.html", {"tour_request": tour_request})


@local_provider_required
def local_request_quote(request, provider, pk):
    if not provider.approved:
        messages.error(request, "Your provider account must be approved before you can send quotations.")
        return redirect("local_provider_dashboard")
    tour_request = get_object_or_404(CustomTourRequest, pk=pk, status=CustomTourRequest.STATUS_OPEN)
    quote = ProviderQuote.objects.filter(request=tour_request, provider=provider).first()
    form = ProviderQuoteForm(request.POST or None, instance=quote)
    if request.method == "POST" and form.is_valid():
        submitted_quote = form.save(commit=False)
        submitted_quote.request = tour_request
        submitted_quote.provider = provider
        submitted_quote.status = ProviderQuote.STATUS_PROPOSED
        submitted_quote.save()
        messages.success(request, "Your quotation was sent to the traveller.")
        return redirect("local_provider_dashboard")
    return render(request, "tours/provider_quote_form.html", {
        "form": form, "tour_request": tour_request, "quote": quote,
    })


@login_required
@require_POST
def accept_provider_quote(request, pk):
    with transaction.atomic():
        tour_request = get_object_or_404(
            CustomTourRequest.objects.select_for_update(),
            customer=request.user,
            status=CustomTourRequest.STATUS_OPEN,
            quotes__pk=pk,
            quotes__status=ProviderQuote.STATUS_PROPOSED,
        )
        quote = get_object_or_404(
            ProviderQuote.objects.select_for_update(),
            pk=pk, request=tour_request, status=ProviderQuote.STATUS_PROPOSED,
        )
        ProviderQuote.objects.filter(
            request=tour_request, status=ProviderQuote.STATUS_PROPOSED,
        ).exclude(pk=quote.pk).update(status=ProviderQuote.STATUS_DECLINED)
        quote.status = ProviderQuote.STATUS_ACCEPTED
        quote.save(update_fields=["status"])
        tour_request.status = CustomTourRequest.STATUS_CLOSED
        tour_request.save(update_fields=["status"])
    messages.success(request, "Quotation selected. Contact the provider to confirm details; no payment was collected.")
    return redirect("local_request_detail", pk=quote.request_id)


@login_required
def book_package(request, pk):
    package = get_object_or_404(_public_packages(), pk=pk)
    available_points = _points_balance(request.user)
    form = BookingForm(
        request.POST or None,
        initial={"travel_date": request.GET.get("travel_date") or timezone.localdate(), "persons": 2},
        available_points=available_points,
    )
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        if data["travel_date"] < timezone.localdate():
            form.add_error("travel_date", "Choose a date in the future.")
        elif data["payment_type"] == Booking.PAYMENT_EMI and not data.get("emi_months"):
            form.add_error("emi_months", "Choose an instalment duration for EMI.")
        elif data["payment_type"] == Booking.PAYMENT_FULL and data.get("advance_amount"):
            form.add_error("advance_amount", "Advance payments are available with an EMI plan only.")
        else:
            total = package.group_price(data["persons"]).quantize(Decimal("0.01"))
            points_to_redeem = data.get("points_to_redeem") or 0
            discount = Decimal(points_to_redeem)
            advance = data.get("advance_amount") or Decimal("0")
            payable = total - discount
            if discount > total:
                form.add_error("points_to_redeem", "Points cannot exceed the trip total.")
            elif advance > payable:
                form.add_error("advance_amount", "Advance cannot exceed the total after points are applied.")
            elif data["payment_type"] == Booking.PAYMENT_EMI and advance >= payable:
                form.add_error("advance_amount", "Leave a positive balance for the instalment plan.")
            else:
                with transaction.atomic():
                    booking = Booking.objects.create(
                        customer=request.user, package=package, travel_date=data["travel_date"],
                        persons=data["persons"],
                        price_per_person=(total / data["persons"]).quantize(Decimal("0.01")),
                        total_price=total, discount_amount=discount,
                        points_redeemed=points_to_redeem, advance_amount=advance,
                        reward_points=int(payable // Decimal("1000")) * 10,
                        payment_type=data["payment_type"],
                    )
                    names = data["group_members"] or [
                        request.user.get_full_name() or request.user.username
                    ] + [f"Traveller {index}" for index in range(2, data["persons"] + 1)]
                    cents = int((payable * 100).to_integral_value(rounding=ROUND_HALF_UP))
                    base_share, extra_cents = divmod(cents, len(names))
                    for index, name in enumerate(names):
                        share_cents = base_share + (1 if index < extra_cents else 0)
                        GroupContribution.objects.create(
                            booking=booking,
                            member_name=name,
                            amount=Decimal(share_cents) / 100,
                        )

                    if data["payment_type"] == Booking.PAYMENT_EMI:
                        months = data["emi_months"]
                        annual_rate = data.get("annual_interest_rate") or Decimal("0")
                        principal = payable - advance
                        monthly_rate = annual_rate / Decimal("1200")
                        factor = (Decimal("1") + monthly_rate) ** months
                        monthly = principal / months if monthly_rate == 0 else principal * monthly_rate * factor / (factor - Decimal("1"))
                        monthly = monthly.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                        first_due_date = _month_offset(timezone.localdate(), 1)
                        EMIPlan.objects.create(
                            booking=booking, months=months, annual_interest_rate=annual_rate,
                            monthly_amount=monthly, first_due_date=first_due_date,
                        )
                        if advance:
                            Payment.objects.create(
                                booking=booking, payment_type=Booking.PAYMENT_ADVANCE,
                                amount=advance, status="demo-scheduled",
                            )
                        outstanding = principal
                        for installment in range(months):
                            interest_due = (outstanding * monthly_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                            amount = monthly if installment < months - 1 else (outstanding + interest_due).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                            outstanding -= amount - interest_due
                            due_date = _month_offset(timezone.localdate(), installment + 1)
                            Payment.objects.create(
                                booking=booking, payment_type=Booking.PAYMENT_EMI,
                                amount=amount, status="demo-scheduled", due_date=due_date,
                            )
                    else:
                        Payment.objects.create(
                            booking=booking, payment_type=Booking.PAYMENT_FULL, amount=payable,
                        )
                return render(request, "tours/booking_confirmation.html", {
                    "booking": booking,
                    "installments": booking.payments.filter(payment_type=Booking.PAYMENT_EMI).order_by("due_date"),
                })
    return render(request, "tours/booking.html", {
        "package": package, "form": form, "available_points": available_points,
        "estimated_total": package.group_price(2),
        "group_prices": {
            str(persons): getattr(package, f"price_for_{persons}") or ""
            for persons in (2, 4, 6)
        },
    })


@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(customer=request.user).select_related(
        "package", "package__agency", "package__local_provider",
    ).order_by("-created_at")
    return render(request, "tours/my_bookings.html", {
        "bookings": bookings.prefetch_related("group_contributions", "payments"),
        "points_balance": _points_balance(request.user),
    })


@login_required
def toggle_group_contribution(request, pk, contribution_id):
    if request.method != "POST":
        return redirect("my_bookings")
    contribution = get_object_or_404(
        GroupContribution,
        pk=contribution_id,
        booking_id=pk,
        booking__customer=request.user,
    )
    contribution.paid = not contribution.paid
    contribution.save(update_fields=["paid", "updated_at"])
    messages.success(request, f"Payment status updated for {contribution.member_name}.")
    return redirect("my_bookings")
