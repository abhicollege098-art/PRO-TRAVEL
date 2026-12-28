from datetime import timedelta
from decimal import Decimal
from io import BytesIO
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import (
    Agency, Booking, CustomTourRequest, EMIPlan, GroupContribution, LocalProvider,
    ProviderQuote, TourPackage,
)


class TravelMateFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        agency_user = User.objects.create_user(username="agency", password="safe-pass-123")
        agency = Agency.objects.create(user=agency_user, name="Green Holidays", contact="+91 90000 00000", approved=True)
        cls.package = TourPackage.objects.create(
            agency=agency, title="Munnar Tea Trail", destination="Munnar", state="Kerala",
            price_per_person=Decimal("5000.00"), duration_days=3,
            facilities="Tea walk, Breakfast", description="A sample Munnar getaway.",
        )
        cls.customer = User.objects.create_user(username="traveller", password="safe-pass-456")

    def test_home_and_search_render_packages(self):
        self.assertTrue(self.package.image_src)
        self.assertContains(self.client.get(reverse("home")), "Explore the world")
        response = self.client.get(reverse("search_tours"), {"destination": "Munnar", "persons": 2, "max_budget": 12000})
        self.assertContains(response, "Munnar Tea Trail")
        self.assertEqual(list(response.context["packages"]), [self.package])

    def test_seed_demo_adds_multi_location_packages_with_different_rates(self):
        call_command("seed_demo")
        packages = TourPackage.objects.exclude(pk=self.package.pk).filter(locations__icontains="Dandeli")
        self.assertGreaterEqual(packages.count(), 3)
        self.assertGreater(packages.values("price_per_person").distinct().count(), 1)
        package = packages.filter(title="Karnataka-Goa Student Adventure").first()
        self.assertIsNotNone(package)
        self.assertIn("Chikmagalur", package.locations)
        self.assertIn("Goa", package.locations)
        self.assertEqual(package.agency.name, "Greenbugs Holidays")
        seeded_images = TourPackage.objects.filter(
            title__in=[
                "Karnataka-Goa Student Adventure", "Premium Chikmagalur-Dandeli-Goa Escape",
                "KL25 Multi-City Group Tour", "KL25 Coastal Plus Package",
                "Travel Makers Karnataka & Goa Week", "Coastal Karnataka Executive Edition",
            ],
        ).values_list("image_url", flat=True).distinct()
        self.assertEqual(len(seeded_images), 6)
        legacy_package = TourPackage.objects.filter(title="Munnar Tea Trail Escape").first()
        if legacy_package:
            self.assertFalse(legacy_package.is_active)

    def test_local_portal_groups_same_destination_by_agency(self):
        agency_user = User.objects.create_user(username="localagency", password="safe-pass-789")
        local_agency = Agency.objects.create(
            user=agency_user, name="Munnar Local Tours", contact="12345", approved=True,
        )
        TourPackage.objects.create(
            agency=self.package.agency, title="Munnar Sunrise Walk", destination="Munnar",
            price_per_person=Decimal("2500.00"), duration_days=1, description="A short sample tour.",
        )
        TourPackage.objects.create(
            agency=local_agency, title="Munnar Family Escape", destination="Munnar",
            price_per_person=Decimal("7000.00"), duration_days=4, description="A family sample tour.",
        )
        TourPackage.objects.create(
            agency=local_agency, title="Kochi Heritage Tour", destination="Kochi",
            price_per_person=Decimal("3000.00"), duration_days=2, description="A city sample tour.",
        )

        response = self.client.get(reverse("local_tour_portal"))
        self.assertEqual(response.status_code, 200)
        munnar = next(group for group in response.context["location_groups"] if group["name"] == "Munnar")
        self.assertEqual(munnar["package_count"], 3)
        self.assertEqual(len(munnar["agencies"]), 2)
        green_holidays = next(group for group in munnar["agencies"] if group["agency"] == self.package.agency)
        self.assertEqual(len(green_holidays["packages"]), 2)
        self.assertContains(response, "Munnar Family Escape")

        filtered = self.client.get(reverse("local_tour_portal"), {"location": "Munnar"})
        self.assertEqual(filtered.context["package_count"], 3)
        self.assertEqual(len(filtered.context["location_groups"]), 1)

    def test_approved_local_provider_packages_are_searchable_and_comparable(self):
        provider_user = User.objects.create_user(username="munnarguide", password="safe-pass-789")
        provider = LocalProvider.objects.create(
            user=provider_user, name="Munnar Local Guide", contact="12345",
            location="Munnar", approved=True,
        )
        self.client.force_login(provider_user)
        self.assertContains(self.client.get(reverse("local_provider_dashboard")), "LOCAL PROVIDER STUDIO")
        self.assertContains(self.client.get(reverse("local_provider_package_create")), "Optional total package price for 2 travellers")
        package = TourPackage.objects.create(
            local_provider=provider, title="Munnar Homestay Walk", destination="Munnar",
            price_per_person=Decimal("4000.00"), price_for_2=Decimal("7000.00"),
            accommodation="Homestay", meals="All meals", local_guide=True,
            transport_included=True, duration_days=2, description="A local sample tour.",
        )
        portal = self.client.get(reverse("local_tour_portal"), {"location": "Munnar"})
        self.assertContains(portal, "Munnar Local Guide")
        self.assertIn(package, [item for group in portal.context["location_groups"] for owner in group["agencies"] for item in owner["packages"]])
        compare = self.client.get(reverse("compare_tours"), {"id": [package.pk, self.package.pk]})
        self.assertContains(compare, "Homestay")
        self.assertContains(compare, "All meals")
        within_group_budget = self.client.get(reverse("search_tours"), {
            "destination": "Munnar", "persons": "2", "max_budget": "7000",
        })
        self.assertEqual(list(within_group_budget.context["packages"]), [package])
        self.assertEqual(within_group_budget.context["packages"][0].selected_group_price, Decimal("7000.00"))
        self.client.force_login(self.customer)
        booking = self.client.post(reverse("book_package", args=[package.pk]), {
            "travel_date": (timezone.localdate() + timedelta(days=30)).isoformat(),
            "persons": 2, "payment_type": "full",
        })
        self.assertContains(booking, "Booking #")
        self.assertEqual(Booking.objects.get(package=package).total_price, Decimal("7000.00"))

    def test_local_provider_registration_requires_admin_approval_for_public_listings(self):
        response = self.client.post(reverse("local_provider_signup"), {
            "name": "Kochi Walks", "contact": "12345", "location": "Kochi",
            "email": "guide@example.test", "username": "kochiguide",
            "password1": "GoodPassword!23", "password2": "GoodPassword!23",
        })
        self.assertRedirects(response, reverse("local_provider_dashboard"))
        provider = LocalProvider.objects.get(user__username="kochiguide")
        self.assertFalse(provider.approved)
        self.assertEqual(self.client.get(reverse("local_tour_portal")).context["package_count"], 1)
        denied = self.client.post(reverse("local_provider_package_create"), {
            "title": "Kochi walk", "destination": "Kochi", "state": "Kerala",
            "price_per_person": "1000", "duration_days": "1", "description": "Sample",
        })
        self.assertRedirects(denied, reverse("local_provider_dashboard"))
        self.assertFalse(provider.packages.exists())

    def test_local_provider_can_upload_a_package_photo(self):
        provider_user = User.objects.create_user(username="photo-guide", password="safe-pass-789")
        LocalProvider.objects.create(
            user=provider_user, name="Munnar Guide", contact="12345",
            location="Munnar", approved=True,
        )
        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color="green").save(image_buffer, format="PNG")
        upload = SimpleUploadedFile("munnar.png", image_buffer.getvalue(), content_type="image/png")
        with tempfile.TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            self.client.force_login(provider_user)
            response = self.client.post(reverse("local_provider_package_create"), {
                "title": "Munnar Photo Tour", "destination": "Munnar", "state": "Kerala",
                "price_per_person": "5000.00", "duration_days": "3",
                "accommodation": "Homestay", "description": "A sample local tour.",
                "is_active": "on", "image": upload,
            })
            self.assertRedirects(response, reverse("local_provider_dashboard"))
            package = TourPackage.objects.get(title="Munnar Photo Tour")
            self.assertTrue(package.image.storage.exists(package.image.name))
            self.assertIn("/media/local_packages/", package.image_src)

    def test_customer_can_request_and_accept_a_local_provider_quote(self):
        provider_user = User.objects.create_user(username="approvedguide", password="safe-pass-789")
        provider = LocalProvider.objects.create(
            user=provider_user, name="Munnar Guides", contact="12345",
            location="Munnar", approved=True,
        )
        self.client.force_login(self.customer)
        created = self.client.post(reverse("local_request_create"), {
            "destination": "Munnar", "persons": 4, "budget": "15000",
            "accommodation": "homestay", "transport_required": "on",
            "sightseeing_locations": "Tea Museum", "details": "Breakfast preferred",
        })
        tour_request = CustomTourRequest.objects.get(customer=self.customer)
        self.assertRedirects(created, reverse("local_request_detail", args=[tour_request.pk]))
        self.client.force_login(provider_user)
        quote_response = self.client.post(reverse("local_request_quote", args=[tour_request.pk]), {
            "total_price": "14000", "accommodation": "Homestay", "meals": "Breakfast",
            "transport_included": "on", "local_guide": "on", "sightseeing": "Tea Museum",
            "itinerary": "Two-day sample plan", "message": "A tailored local proposal.",
        })
        self.assertRedirects(quote_response, reverse("local_provider_dashboard"))
        quote = ProviderQuote.objects.get(request=tour_request, provider=provider)
        self.client.force_login(self.customer)
        self.assertContains(self.client.get(reverse("local_request_detail", args=[tour_request.pk])), "Munnar Guides")
        accepted = self.client.post(reverse("accept_provider_quote", args=[quote.pk]))
        self.assertRedirects(accepted, reverse("local_request_detail", args=[tour_request.pk]))
        quote.refresh_from_db()
        tour_request.refresh_from_db()
        self.assertEqual(quote.status, ProviderQuote.STATUS_ACCEPTED)
        self.assertEqual(tour_request.status, CustomTourRequest.STATUS_CLOSED)

    def test_custom_requests_and_quotes_are_private_to_their_customer(self):
        tour_request = CustomTourRequest.objects.create(
            customer=self.customer, destination="Munnar", persons=2, budget=Decimal("10000"),
        )
        provider_user = User.objects.create_user(username="quoteprovider", password="safe-pass-789")
        provider = LocalProvider.objects.create(
            user=provider_user, name="Local guide", contact="12345", location="Munnar", approved=True,
        )
        quote = ProviderQuote.objects.create(
            request=tour_request, provider=provider, total_price=Decimal("9000"), accommodation="Homestay",
        )
        other_user = User.objects.create_user(username="notowner", password="safe-pass-987")
        self.client.force_login(other_user)
        self.assertEqual(self.client.get(reverse("local_request_detail", args=[tour_request.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("accept_provider_quote", args=[quote.pk])).status_code, 404)

    def test_details_compare_and_emi_pages_render(self):
        detail = self.client.get(reverse("package_detail", args=[self.package.pk]), {"travel_date": "2030-01-15"})
        self.assertContains(detail, "Munnar Tea Trail")
        self.assertContains(detail, "2030-01-15")
        compare = self.client.get(reverse("compare_tours"), {"id": [self.package.pk]})
        self.assertContains(compare, "Green Holidays")
        self.assertContains(self.client.get(reverse("emi_calculator")), "EMI calculator")
        self.assertContains(self.client.get(reverse("plan_trip")), "A smarter way")

    def test_package_can_be_booked_with_interest_free_emi(self):
        self.client.force_login(self.customer)
        response = self.client.post(reverse("book_package", args=[self.package.pk]), {
            "travel_date": (timezone.localdate() + timedelta(days=30)).isoformat(),
            "persons": 2, "payment_type": "emi", "emi_months": 5, "annual_interest_rate": "0",
        })
        self.assertContains(response, "Booking #")
        booking = Booking.objects.get(customer=self.customer)
        self.assertEqual(booking.total_price, Decimal("10000.00"))
        self.assertEqual(booking.emi_plan.monthly_amount, Decimal("2000.00"))
        self.assertEqual(EMIPlan.objects.count(), 1)

    def test_unapproved_agency_package_is_not_public(self):
        agency_user = User.objects.create_user(username="pendingagency", password="safe-pass-789")
        pending = Agency.objects.create(user=agency_user, name="Pending Tours", contact="12345")
        hidden = TourPackage.objects.create(
            agency=pending, title="Hidden trip", destination="Kochi", price_per_person=1000,
            duration_days=1, description="Not public yet.",
        )
        response = self.client.get(reverse("package_detail", args=[hidden.pk]))
        self.assertEqual(response.status_code, 404)

    def test_customer_registration_creates_account(self):
        response = self.client.post(reverse("signup"), {
            "first_name": "Asha", "email": "asha@example.test", "username": "asha",
            "password1": "GoodPassword!23", "password2": "GoodPassword!23",
        })
        self.assertRedirects(response, reverse("home"))
        self.assertTrue(User.objects.filter(username="asha", first_name="Asha").exists())

    def test_agency_dashboard_requires_agency_account(self):
        self.client.force_login(self.customer)
        response = self.client.get(reverse("agency_dashboard"))
        self.assertRedirects(response, reverse("home"))

    def test_booking_page_shows_correct_initial_group_total(self):
        self.client.force_login(self.customer)
        response = self.client.get(reverse("book_package", args=[self.package.pk]))
        self.assertContains(response, "₹10000")

    def test_planner_matches_packages_allocates_budget_and_orders_stops(self):
        response = self.client.get(reverse("plan_trip"), {
            "destination": "Munnar",
            "budget": "30000",
            "persons": "4",
            "days": "3",
            "travel_month": "8",
            "route_stops": "Tea Museum, 10.0892, 77.0597\nMattupetty Dam, 10.1050, 77.1230",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["packages"]), [self.package])
        self.assertEqual(response.context["budget_breakdown"][0]["amount"], Decimal("12000"))
        self.assertEqual(response.context["budget_breakdown"][1]["amount"], Decimal("7500"))
        self.assertEqual(response.context["ordered_route"][0]["name"], "Tea Museum")
        self.assertContains(response, "Find hospitals near")
        self.assertIn(self.package, response.context["suggested_destinations"])

    def test_planner_selects_multiple_tourist_locations_and_all_districts(self):
        TourPackage.objects.create(
            agency=self.package.agency, title="Wayanad Forest Break",
            destination="Wayanad", state="Kerala", price_per_person=Decimal("4500.00"),
            duration_days=2, description="A sample Wayanad tour.",
        )
        response = self.client.get(reverse("plan_trip"), {
            "budget": "40000",
            "persons": "4",
            "days": "3",
            "tourist_locations": ["Munnar", "Edakkal Caves"],
        })
        self.assertEqual(
            {package.destination for package in response.context["packages"]},
            {"Munnar", "Wayanad"},
        )
        self.assertContains(response, "Bekal Fort")
        for district in (
            "Thiruvananthapuram", "Kollam", "Pathanamthitta", "Alappuzha",
            "Kottayam", "Idukki", "Ernakulam", "Thrissur", "Palakkad",
            "Malappuram", "Kozhikode", "Wayanad", "Kannur", "Kasaragod",
        ):
            self.assertContains(response, district)

    def test_comparison_highlights_lowest_listed_price(self):
        cheaper = TourPackage.objects.create(
            agency=self.package.agency,
            title="Kochi Budget Weekend",
            destination="Kochi",
            price_per_person=Decimal("3000.00"),
            duration_days=2,
            description="Illustrative lower-price package.",
        )
        response = self.client.get(reverse("compare_tours"), {"id": [self.package.pk, cheaper.pk]})
        self.assertEqual(response.context["best_deal_id"], cheaper.pk)
        self.assertContains(response, "Lowest listed price")

    def test_booking_tracks_advance_rewards_shares_and_scheduled_emi(self):
        Booking.objects.create(
            customer=self.customer, package=self.package,
            travel_date=timezone.localdate() + timedelta(days=40), persons=1,
            price_per_person=Decimal("1000.00"), total_price=Decimal("1000.00"),
            payment_type=Booking.PAYMENT_FULL, reward_points=500,
        )
        self.client.force_login(self.customer)
        response = self.client.post(reverse("book_package", args=[self.package.pk]), {
            "travel_date": (timezone.localdate() + timedelta(days=60)).isoformat(),
            "persons": 2, "payment_type": "emi", "emi_months": 5,
            "annual_interest_rate": "0", "advance_amount": "1000",
            "points_to_redeem": "100", "group_members": "Asha, Ravi",
        })
        self.assertContains(response, "Illustrative instalment schedule")
        booking = Booking.objects.filter(customer=self.customer).order_by("-id").first()
        self.assertEqual(booking.total_price, Decimal("10000.00"))
        self.assertEqual(booking.payable_total, Decimal("9900.00"))
        self.assertEqual(booking.emi_plan.monthly_amount, Decimal("1780.00"))
        self.assertEqual(booking.reward_points, 90)
        self.assertEqual(booking.group_contributions.count(), 2)
        self.assertEqual(sum(booking.group_contributions.values_list("amount", flat=True)), Decimal("9900.00"))
        self.assertEqual(booking.payments.filter(payment_type=Booking.PAYMENT_EMI).count(), 5)
        self.assertTrue(booking.payments.filter(payment_type=Booking.PAYMENT_ADVANCE, amount=Decimal("1000.00")).exists())

    def test_group_contribution_toggle_is_limited_to_booking_owner(self):
        booking = Booking.objects.create(
            customer=self.customer, package=self.package,
            travel_date=timezone.localdate() + timedelta(days=30), persons=1,
            price_per_person=Decimal("5000.00"), total_price=Decimal("5000.00"),
            payment_type=Booking.PAYMENT_FULL,
        )
        contribution = GroupContribution.objects.create(
            booking=booking, member_name="Asha", amount=Decimal("5000.00"),
        )
        self.client.force_login(self.customer)
        response = self.client.post(reverse(
            "toggle_group_contribution", args=[booking.pk, contribution.pk],
        ))
        self.assertRedirects(response, reverse("my_bookings"))
        contribution.refresh_from_db()
        self.assertTrue(contribution.paid)

        other_user = User.objects.create_user(username="other", password="safe-pass-789")
        self.client.force_login(other_user)
        forbidden = self.client.post(reverse(
            "toggle_group_contribution", args=[booking.pk, contribution.pk],
        ))
        self.assertEqual(forbidden.status_code, 404)
