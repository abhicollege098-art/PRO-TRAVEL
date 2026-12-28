from math import isfinite

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import CustomTourRequest, ProviderQuote, TourPackage


KERALA_LOCATION_GROUPS = (
    ("Thiruvananthapuram", ("Kovalam", "Varkala", "Ponmudi", "Poovar", "Neyyar Dam")),
    ("Kollam", ("Ashtamudi Lake", "Jatayu Earth's Center", "Munroe Island", "Thangassery Lighthouse")),
    ("Pathanamthitta", ("Gavi", "Aranmula", "Perunthenaruvi Waterfall", "Sabarimala")),
    ("Alappuzha", ("Alleppey", "Marari Beach", "Kuttanad", "Krishnapuram Palace")),
    ("Kottayam", ("Kumarakom", "Illikkal Kallu", "Vaikom", "Aruvikkuzhi Waterfall")),
    ("Idukki", ("Munnar", "Thekkady", "Kumily", "Mattupetty", "Eravikulam National Park", "Vagamon")),
    ("Ernakulam", ("Kochi", "Fort Kochi", "Cherai Beach", "Thattekad Bird Sanctuary", "Bhoothathankettu")),
    ("Thrissur", ("Athirappilly Waterfalls", "Guruvayur", "Thrissur", "Peechi Dam")),
    ("Palakkad", ("Malampuzha Dam", "Nelliyampathy", "Silent Valley National Park", "Parambikulam Tiger Reserve")),
    ("Malappuram", ("Nilambur", "Kottakkunnu", "Thirunavaya", "Bharathapuzha River")),
    ("Kozhikode", ("Kozhikode Beach", "Kappad Beach", "Beypore", "Thusharagiri Waterfalls")),
    ("Wayanad", ("Edakkal Caves", "Banasura Sagar Dam", "Chembra Peak", "Soochipara Waterfalls", "Pookode Lake")),
    ("Kannur", ("Muzhappilangad Drive-in Beach", "St. Angelo Fort", "Payyambalam Beach", "Parassinikadavu")),
    ("Kasaragod", ("Bekal Fort", "Ranipuram", "Chandragiri Fort", "Ananthapura Lake Temple")),
)


class CustomerSignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, label="Your name")
    email = forms.EmailField()

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("first_name", "email", "username")
        labels = {"username": "Choose a username"}


class AgencySignUpForm(UserCreationForm):
    name = forms.CharField(max_length=120, label="Agency name")
    contact = forms.CharField(max_length=40)
    email = forms.EmailField()
    username = forms.CharField(max_length=150)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("name", "contact", "email", "username")


class LocalProviderSignUpForm(UserCreationForm):
    name = forms.CharField(max_length=120, label="Provider or guide name")
    contact = forms.CharField(max_length=40)
    location = forms.CharField(max_length=120, label="Base location")
    email = forms.EmailField()
    username = forms.CharField(max_length=150)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("name", "contact", "location", "email", "username")


class TourPackageForm(forms.ModelForm):
    class Meta:
        model = TourPackage
        fields = (
            "title", "destination", "state", "locations", "itinerary", "price_per_person",
            "price_for_2", "price_for_4", "price_for_6", "duration_days", "image_url", "image", "accommodation", "meals", "transport_included",
            "local_guide", "sightseeing_included", "facilities", "description", "is_active",
        )
        widgets = {
            "locations": forms.TextInput(attrs={"placeholder": "Chikmagalur, Dandeli, Goa, Malpe"}),
            "itinerary": forms.Textarea(attrs={"rows": 5}),
            "description": forms.Textarea(attrs={"rows": 4}),
            "facilities": forms.TextInput(attrs={"placeholder": "Breakfast, sightseeing, tea plantation walk"}),
        }
        labels = {
            "price_for_2": "Optional total package price for 2 travellers",
            "price_for_4": "Optional total package price for 4 travellers",
            "price_for_6": "Optional total package price for 6 travellers",
            "image": "Upload a package photograph",
        }
        help_texts = {
            "price_per_person": "Fallback per-person price used when a group price below is not set.",
            "price_for_2": "Leave blank to use the per-person price.",
            "price_for_4": "Leave blank to use the per-person price.",
            "price_for_6": "Leave blank to use the per-person price.",
            "image": "JPG, PNG, or WebP; maximum 5 MB. You can also provide an image URL.",
        }


class CustomTourRequestForm(forms.ModelForm):
    class Meta:
        model = CustomTourRequest
        fields = (
            "destination", "persons", "budget", "accommodation", "transport_required",
            "sightseeing_locations", "details",
        )
        widgets = {
            "sightseeing_locations": forms.TextInput(attrs={"placeholder": "Tea Museum, Mattupetty Dam"}),
            "details": forms.Textarea(attrs={"rows": 4, "placeholder": "Dates, preferences, accessibility needs, or other requirements"}),
        }
        labels = {
            "persons": "Number of travellers",
            "budget": "Maximum total group budget (₹)",
            "sightseeing_locations": "Preferred sightseeing locations",
        }


class ProviderQuoteForm(forms.ModelForm):
    class Meta:
        model = ProviderQuote
        fields = (
            "total_price", "accommodation", "meals", "transport_included",
            "local_guide", "sightseeing", "itinerary", "message",
        )
        widgets = {
            "sightseeing": forms.TextInput(attrs={"placeholder": "Places included in this quote"}),
            "itinerary": forms.Textarea(attrs={"rows": 4}),
            "message": forms.Textarea(attrs={"rows": 3, "placeholder": "What makes this proposal a good fit?"}),
        }
        labels = {"total_price": "Total quote for all travellers (₹)"}


class BookingForm(forms.Form):
    travel_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    persons = forms.IntegerField(min_value=1, max_value=20, initial=2)
    payment_type = forms.ChoiceField(choices=(("full", "Pay in full"), ("emi", "Monthly instalments (EMI)")))
    emi_months = forms.IntegerField(min_value=2, max_value=24, initial=5, required=False)
    annual_interest_rate = forms.DecimalField(min_value=0, max_value=36, initial=0, decimal_places=2, required=False)
    advance_amount = forms.DecimalField(min_value=0, max_digits=12, decimal_places=2, initial=0, required=False)
    points_to_redeem = forms.IntegerField(min_value=0, initial=0, required=False)
    group_members = forms.CharField(
        required=False,
        label="Traveller names for split tracking (comma-separated)",
        widget=forms.TextInput(attrs={"placeholder": "You, Alex, Sam"}),
    )

    def __init__(self, *args, available_points=0, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["points_to_redeem"].max_value = available_points

    def clean_group_members(self):
        return [name.strip() for name in self.cleaned_data["group_members"].split(",") if name.strip()]

    def clean(self):
        cleaned_data = super().clean()
        names = cleaned_data.get("group_members", [])
        persons = cleaned_data.get("persons")
        if names and persons and len(names) != persons:
            self.add_error("group_members", "Enter one name for each traveller, or leave this blank.")
        return cleaned_data


class TourPlannerForm(forms.Form):
    destination = forms.CharField(max_length=100, required=False, label="Preferred destination")
    districts = forms.MultipleChoiceField(
        choices=[(district, district) for district, _locations in KERALA_LOCATION_GROUPS],
        required=False,
    )
    tourist_locations = forms.MultipleChoiceField(
        choices=[
            (location, location)
            for _district, locations in KERALA_LOCATION_GROUPS
            for location in locations
        ],
        required=False,
    )
    budget = forms.DecimalField(min_value=1, max_digits=12, decimal_places=2, label="Total group budget (₹)")
    persons = forms.IntegerField(min_value=1, max_value=20, initial=2)
    days = forms.IntegerField(min_value=1, max_value=30, initial=3, label="Trip days")
    travel_month = forms.IntegerField(min_value=1, max_value=12, required=False, label="Travel month")
    route_stops = forms.CharField(
        required=False,
        label="Stops to arrange (optional)",
        help_text="One stop per line: Name, latitude, longitude. Use decimal coordinates.",
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "Tea Museum, 10.0892, 77.0597\nMattupetty Dam, 10.1050, 77.1230"}),
    )

    def clean_route_stops(self):
        raw_stops = self.cleaned_data["route_stops"].strip()
        if not raw_stops:
            return []
        stops = []
        for line_number, line in enumerate(raw_stops.splitlines(), start=1):
            parts = [part.strip() for part in line.split(",")]
            if len(parts) != 3 or not parts[0]:
                raise forms.ValidationError(f"Line {line_number}: use Name, latitude, longitude.")
            try:
                latitude, longitude = float(parts[1]), float(parts[2])
            except ValueError:
                raise forms.ValidationError(f"Line {line_number}: coordinates must be numbers.")
            if not isfinite(latitude) or not isfinite(longitude) or not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
                raise forms.ValidationError(f"Line {line_number}: coordinates are out of range.")
            stops.append({"name": parts[0], "latitude": latitude, "longitude": longitude})
        if len(stops) < 2:
            raise forms.ValidationError("Add at least two stops to arrange a route.")
        if len(stops) > 12:
            raise forms.ValidationError("Add no more than 12 stops at a time.")
        return stops
