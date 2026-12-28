from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models


DESTINATION_IMAGE_URLS = {
    "alleppey": "https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?auto=format&fit=crop&w=1200&q=85",
    "chikmagalur": "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=1200&q=85",
    "dandeli": "https://images.unsplash.com/photo-1511497584788-876760111969?auto=format&fit=crop&w=1200&q=85",
    "goa": "https://images.unsplash.com/photo-1519046904884-53103b34b206?auto=format&fit=crop&w=1200&q=85",
    "kochi": "https://images.unsplash.com/photo-1518548419970-58e3b4079ab2?auto=format&fit=crop&w=1200&q=85",
    "malpe": "https://images.unsplash.com/photo-1500375592092-40eb2168fd21?auto=format&fit=crop&w=1200&q=85",
    "munnar": "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=1200&q=85",
    "udupi": "https://images.unsplash.com/photo-1518837695005-2083093ee35b?auto=format&fit=crop&w=1200&q=85",
    "wayanad": "https://images.unsplash.com/photo-1511497584788-876760111969?auto=format&fit=crop&w=1200&q=85",
}
DEFAULT_PACKAGE_IMAGE_URL = "https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=1200&q=85"


def validate_package_image_size(image):
    if image.size > 5 * 1024 * 1024:
        raise ValidationError("Package images must be 5 MB or smaller.")


class Agency(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="agency")
    name = models.CharField(max_length=120)
    contact = models.CharField(max_length=40)
    description = models.TextField(blank=True)
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class LocalProvider(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="local_provider")
    name = models.CharField(max_length=120)
    contact = models.CharField(max_length=40)
    location = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class TourPackage(models.Model):
    agency = models.ForeignKey(Agency, on_delete=models.CASCADE, related_name="packages", null=True, blank=True)
    local_provider = models.ForeignKey(
        LocalProvider, on_delete=models.CASCADE, related_name="packages", null=True, blank=True,
    )
    title = models.CharField(max_length=140)
    destination = models.CharField(max_length=100)
    state = models.CharField(max_length=80, default="Kerala")
    locations = models.CharField(max_length=300, blank=True, help_text="Separate visited locations with commas")
    itinerary = models.TextField(blank=True)
    price_per_person = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    price_for_2 = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(Decimal("0.01"))])
    price_for_4 = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(Decimal("0.01"))])
    price_for_6 = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(Decimal("0.01"))])
    duration_days = models.PositiveSmallIntegerField(default=3)
    image_url = models.URLField(blank=True)
    image = models.ImageField(
        upload_to="local_packages/",
        blank=True,
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"]), validate_package_image_size],
    )
    facilities = models.CharField(max_length=300, blank=True, help_text="Separate facilities with commas")
    accommodation = models.CharField(max_length=120, blank=True)
    meals = models.CharField(max_length=120, blank=True)
    transport_included = models.BooleanField(default=False)
    local_guide = models.BooleanField(default=False)
    sightseeing_included = models.BooleanField(default=False)
    description = models.TextField()
    is_active = models.BooleanField(default=True)
    illustrative = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["price_per_person", "title"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(agency__isnull=False, local_provider__isnull=True)
                    | models.Q(agency__isnull=True, local_provider__isnull=False)
                ),
                name="tour_package_has_one_owner",
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def facility_list(self):
        return [item.strip() for item in self.facilities.split(",") if item.strip()]

    @property
    def provider_name(self):
        return self.local_provider.name if self.local_provider_id else self.agency.name

    @property
    def provider_description(self):
        owner = self.local_provider if self.local_provider_id else self.agency
        return owner.description

    @property
    def provider_contact(self):
        owner = self.local_provider if self.local_provider_id else self.agency
        return owner.contact

    @property
    def image_src(self):
        return self.image.url if self.image else self.image_url

    def group_price(self, persons):
        tier_price = {
            2: self.price_for_2,
            4: self.price_for_4,
            6: self.price_for_6,
        }.get(persons)
        if tier_price is not None:
            return tier_price
        return self.price_per_person * persons

    def save(self, *args, **kwargs):
        if not self.image and not self.image_url:
            self.image_url = DESTINATION_IMAGE_URLS.get(
                self.destination.strip().casefold(),
                DEFAULT_PACKAGE_IMAGE_URL,
            )
        super().save(*args, **kwargs)


class Booking(models.Model):
    PAYMENT_FULL = "full"
    PAYMENT_EMI = "emi"
    PAYMENT_ADVANCE = "advance"
    PAYMENT_CHOICES = [
        (PAYMENT_FULL, "Pay in full"),
        (PAYMENT_EMI, "Monthly instalments (EMI)"),
        (PAYMENT_ADVANCE, "Advance payment"),
    ]
    STATUS_CHOICES = [("confirmed", "Confirmed"), ("cancelled", "Cancelled")]

    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tour_bookings")
    package = models.ForeignKey(TourPackage, on_delete=models.PROTECT, related_name="bookings")
    travel_date = models.DateField()
    persons = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    price_per_person = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    advance_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    points_redeemed = models.PositiveIntegerField(default=0)
    reward_points = models.PositiveIntegerField(default=0)
    payment_type = models.CharField(max_length=10, choices=PAYMENT_CHOICES)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="confirmed")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Booking #{self.pk} — {self.package.title}"

    @property
    def payable_total(self):
        return self.total_price - self.discount_amount


class Payment(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="payments")
    payment_type = models.CharField(max_length=10, choices=Booking.PAYMENT_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, default="demo-pending")
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.payment_type} payment for booking #{self.booking_id}"


class EMIPlan(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="emi_plan")
    months = models.PositiveSmallIntegerField()
    annual_interest_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    monthly_amount = models.DecimalField(max_digits=12, decimal_places=2)
    first_due_date = models.DateField(default=date.today)

    def __str__(self):
        return f"{self.months}-month plan for booking #{self.booking_id}"


class GroupContribution(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="group_contributions")
    member_name = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    paid = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.member_name} — booking #{self.booking_id}"


class CustomTourRequest(models.Model):
    ACCOMMODATION_CHOICES = [
        ("any", "No preference"),
        ("hotel", "Hotel"),
        ("homestay", "Homestay"),
        ("resort", "Resort"),
        ("villa", "Villa"),
    ]
    STATUS_OPEN = "open"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [(STATUS_OPEN, "Open"), (STATUS_CLOSED, "Closed")]

    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="custom_tour_requests")
    destination = models.CharField(max_length=100)
    persons = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    budget = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("1"))])
    accommodation = models.CharField(max_length=20, choices=ACCOMMODATION_CHOICES, default="any")
    transport_required = models.BooleanField(default=False)
    sightseeing_locations = models.CharField(max_length=300, blank=True)
    details = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.destination} request from {self.customer}"


class ProviderQuote(models.Model):
    STATUS_PROPOSED = "proposed"
    STATUS_ACCEPTED = "accepted"
    STATUS_DECLINED = "declined"
    STATUS_CHOICES = [
        (STATUS_PROPOSED, "Proposed"),
        (STATUS_ACCEPTED, "Accepted"),
        (STATUS_DECLINED, "Declined"),
    ]

    request = models.ForeignKey(CustomTourRequest, on_delete=models.CASCADE, related_name="quotes")
    provider = models.ForeignKey(LocalProvider, on_delete=models.CASCADE, related_name="quotes")
    total_price = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    accommodation = models.CharField(max_length=120)
    meals = models.CharField(max_length=120, blank=True)
    transport_included = models.BooleanField(default=False)
    local_guide = models.BooleanField(default=False)
    sightseeing = models.CharField(max_length=300, blank=True)
    itinerary = models.TextField(blank=True)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PROPOSED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["total_price", "created_at"]
        constraints = [
            models.UniqueConstraint(fields=["request", "provider"], name="one_quote_per_provider_request"),
        ]

    def __str__(self):
        return f"Quote for request #{self.request_id} from {self.provider.name}"
