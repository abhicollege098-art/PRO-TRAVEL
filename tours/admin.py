from django.contrib import admin

from .models import (
    Agency, Booking, CustomTourRequest, EMIPlan, GroupContribution, LocalProvider,
    Payment, ProviderQuote, TourPackage,
)


@admin.register(Agency)
class AgencyAdmin(admin.ModelAdmin):
    list_display = ("name", "contact", "approved", "created_at")
    list_filter = ("approved",)
    search_fields = ("name", "user__email")
    actions = ("approve_agencies",)

    @admin.action(description="Approve selected agencies")
    def approve_agencies(self, _request, queryset):
        queryset.update(approved=True)


@admin.register(LocalProvider)
class LocalProviderAdmin(admin.ModelAdmin):
    list_display = ("name", "contact", "location", "approved", "created_at")
    list_filter = ("approved", "location")
    search_fields = ("name", "user__email", "location")
    actions = ("approve_providers",)

    @admin.action(description="Approve selected local providers")
    def approve_providers(self, _request, queryset):
        queryset.update(approved=True)


@admin.register(TourPackage)
class TourPackageAdmin(admin.ModelAdmin):
    list_display = ("title", "destination", "locations", "agency", "local_provider", "price_per_person", "is_active")
    list_filter = ("is_active", "destination")
    search_fields = ("title", "destination", "agency__name")


class EMIPlanInline(admin.StackedInline):
    model = EMIPlan
    extra = 0


class GroupContributionInline(admin.TabularInline):
    model = GroupContribution
    extra = 0


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "package", "travel_date", "persons", "total_price", "discount_amount", "payment_type", "status")
    list_filter = ("payment_type", "status", "created_at")
    search_fields = ("customer__username", "package__title")
    inlines = (EMIPlanInline, GroupContributionInline)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("booking", "payment_type", "amount", "status", "due_date", "created_at")
    list_filter = ("payment_type", "status")


@admin.register(GroupContribution)
class GroupContributionAdmin(admin.ModelAdmin):
    list_display = ("booking", "member_name", "amount", "paid", "updated_at")
    list_filter = ("paid",)
    search_fields = ("member_name", "booking__customer__username")


@admin.register(CustomTourRequest)
class CustomTourRequestAdmin(admin.ModelAdmin):
    list_display = ("destination", "customer", "persons", "budget", "status", "created_at")
    list_filter = ("status", "accommodation", "created_at")
    search_fields = ("destination", "customer__username", "sightseeing_locations")


@admin.register(ProviderQuote)
class ProviderQuoteAdmin(admin.ModelAdmin):
    list_display = ("request", "provider", "total_price", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("request__destination", "provider__name")
