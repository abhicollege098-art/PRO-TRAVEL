from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from tours.models import Agency, TourPackage


SAMPLE_PACKAGES = [
    {
        "title": "Karnataka-Goa Student Adventure", "destination": "Chikmagalur", "state": "Karnataka",
        "locations": "Chikmagalur, Dandeli, Goa, St. Mary's Island, Malpe",
        "itinerary": "Day 1: Overnight departure and dinner\nDay 2: Chikmagalur sightseeing and jeep safari, then move to Dandeli\nDay 3: Dandeli water activities, trekking and resort activities\nDay 4-5: Goa churches, forts, beaches and free time\nDay 6: St. Mary's Island, Malpe Beach and return",
        "price_per_person": "6499.00", "duration_days": 6,
        "image_url": "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=1200&q=85",
        "facilities": "Non-AC pushback bus, 3 meals, Resort stays, Jeep safari, Water activities",
        "description": "A demo 6-day group adventure inspired by the Greenbugs Holidays brochure, covering Chikmagalur, Dandeli, Goa and the Malpe coastline.",
        "agency": "Greenbugs Holidays", "username": "greenholidays",
    },
    {
        "title": "Premium Chikmagalur-Dandeli-Goa Escape", "destination": "Goa", "state": "Goa",
        "locations": "Chikmagalur, Dandeli, Goa, Udupi, Malpe",
        "itinerary": "Day 1: Overnight journey and dinner\nDay 2: Jeep trekking in Chikmagalur and transfer to Dandeli\nDay 3: Kayaking, rafting, zorbing and resort activities in Dandeli\nDay 4-5: Old Goa, Aguada Fort, beaches and free time\nDay 6: Udupi Temple, Malpe Beach and island visit",
        "price_per_person": "7999.00", "duration_days": 6,
        "image_url": "https://images.unsplash.com/photo-1519046904884-53103b34b206?auto=format&fit=crop&w=1200&q=85",
        "facilities": "Enhanced stays, 3 meals, Mineral water, Guided sightseeing, DJ/camp fire",
        "description": "An illustrative premium-rate edition of the South India group route with enhanced stays and the same multi-location itinerary.",
        "agency": "Greenbugs Holidays", "username": "greenholidays",
    },
    {
        "title": "KL25 Multi-City Group Tour", "destination": "Dandeli", "state": "Karnataka",
        "locations": "Chikmagalur, Dandeli, Goa, Udupi",
        "itinerary": "Day 1: Pickup and overnight journey\nDay 2: Chikmagalur jeep trekking and Honnammana Falls\nDay 3: Dandeli kayaking, raft boating, zorbing and trekking\nDay 4-5: Goa sightseeing and free time\nDay 6: Udupi, Malpe Beach and St. Mary's Island",
        "price_per_person": "5999.00", "duration_days": 6,
        "image_url": "https://images.unsplash.com/photo-1511497584788-876760111969?auto=format&fit=crop&w=1200&q=85",
        "facilities": "Pushback bus, Accommodation, Unlimited food, Entry fees, Experienced guide",
        "description": "A budget-style KL25-inspired group itinerary for travellers visiting Chikmagalur, Dandeli, Goa and Udupi.",
        "agency": "KL25 Tour Packages", "username": "keralatravels",
    },
    {
        "title": "KL25 Coastal Plus Package", "destination": "Udupi", "state": "Karnataka",
        "locations": "Chikmagalur, Dandeli, Goa, Udupi, Malpe",
        "itinerary": "Day 1-2: Pickup, overnight journey and Chikmagalur sights\nDay 3: Dandeli water and resort activities\nDay 4-5: Goa fort, museum, beaches and shopping\nDay 6: Udupi Temple, Malpe Beach and St. Mary's Island",
        "price_per_person": "6999.00", "duration_days": 6,
        "image_url": "https://images.unsplash.com/photo-1518837695005-2083093ee35b?auto=format&fit=crop&w=1200&q=85",
        "facilities": "Quality accommodation, 3 daily meals, Bus transport, Guide, Entry tickets",
        "description": "A higher-rate coastal edition inspired by the KL25 route, including Udupi and Malpe highlights.",
        "agency": "KL25 Tour Packages", "username": "keralatravels",
    },
    {
        "title": "Travel Makers Karnataka & Goa Week", "destination": "Malpe", "state": "Karnataka",
        "locations": "Chikmagalur, Dandeli, Goa, Malpe",
        "itinerary": "Day 1: Pickup from the college and overnight journey\nDay 2: Hassan, Chikmagalur jeep trek and Dandeli transfer\nDay 3: Dandeli water activities and resort entertainment\nDay 4: Old Goa, Panaji shopping and beaches\nDay 5: Free day in Goa\nDay 6: Malpe boating and St. Mary's Island",
        "price_per_person": "6250.00", "duration_days": 6,
        "image_url": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1200&q=85",
        "facilities": "Pushback bus, 4-share rooms, Breakfast lunch dinner, Entry tickets, Tour guide",
        "description": "An illustrative group package modeled on the Travel Company Tour Makers brochure across Karnataka and Goa.",
        "agency": "Travel Company Tour Makers", "username": "exploreindia",
    },
    {
        "title": "Coastal Karnataka Executive Edition", "destination": "Goa", "state": "Karnataka-Goa",
        "locations": "Chikmagalur, Dandeli, Goa, Malpe",
        "itinerary": "Day 1-2: Overnight departure and Chikmagalur sightseeing\nDay 3: Dandeli water sports and indoor activities\nDay 4-5: Goa heritage, fort and beach stops\nDay 6: St. Mary's Island and Malpe boating",
        "price_per_person": "7250.00", "duration_days": 6,
        "image_url": "https://images.unsplash.com/photo-1500375592092-40eb2168fd21?auto=format&fit=crop&w=1200&q=85",
        "facilities": "Enhanced rooms, 3 daily meals, Mineral water, Guided activities, Return transport",
        "description": "A second, higher illustrative rate for the same multi-location route, intended to demonstrate package comparison.",
        "agency": "Travel Company Tour Makers", "username": "exploreindia",
    },
]


class Command(BaseCommand):
    help = "Create illustrative local agencies and multi-location tour packages."

    def handle(self, *_args, **_options):
        for item in SAMPLE_PACKAGES:
            username = item.pop("username")
            agency_name = item.pop("agency")
            user, created = User.objects.get_or_create(username=username, defaults={"email": f"{username}@example.test"})
            if created:
                user.set_password("demo-pass-123")
                user.save()
            agency, _ = Agency.objects.update_or_create(
                user=user,
                defaults={
                    "name": agency_name,
                    "contact": "+91 90000 00000",
                    "approved": True,
                    "description": f"A sample travel team for multi-location Karnataka-Goa tours.",
                },
            )
            TourPackage.objects.update_or_create(
                agency=agency, title=item["title"], defaults={**item, "agency": agency, "illustrative": True},
            )
            item["username"] = username
            item["agency"] = agency_name
        for legacy_title in (
            "Munnar Tea Trail Escape",
            "Alleppey Backwater Hideaway",
            "Wayanad Wild & Wonderful",
            "Kochi Culture Weekend",
        ):
            TourPackage.objects.filter(title=legacy_title).update(is_active=False)
        self.stdout.write(self.style.SUCCESS("Illustrative multi-location Karnataka-Goa tour packages are ready."))
        self.stdout.write("Demo agency accounts use the password: demo-pass-123")
