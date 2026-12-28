from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("tours/", views.search_tours, name="search_tours"),
    path("local-tours/", views.local_tour_portal, name="local_tour_portal"),
    path("tours/<int:pk>/", views.package_detail, name="package_detail"),
    path("compare/", views.compare_tours, name="compare_tours"),
    path("emi-calculator/", views.emi_calculator, name="emi_calculator"),
    path("plan/", views.plan_trip, name="plan_trip"),
    path("register/", views.signup, name="signup"),
    path("agency/register/", views.agency_signup, name="agency_signup"),
    path("local-provider/register/", views.local_provider_signup, name="local_provider_signup"),
    path("local-provider/", views.local_provider_dashboard, name="local_provider_dashboard"),
    path("local-provider/packages/new/", views.local_provider_package_create, name="local_provider_package_create"),
    path("local-provider/packages/<int:pk>/edit/", views.local_provider_package_edit, name="local_provider_package_edit"),
    path("local-provider/packages/<int:pk>/delete/", views.local_provider_package_delete, name="local_provider_package_delete"),
    path("local-requests/", views.local_request_list, name="local_request_list"),
    path("local-requests/new/", views.local_request_create, name="local_request_create"),
    path("local-requests/<int:pk>/", views.local_request_detail, name="local_request_detail"),
    path("local-requests/<int:pk>/quote/", views.local_request_quote, name="local_request_quote"),
    path("local-quotes/<int:pk>/accept/", views.accept_provider_quote, name="accept_provider_quote"),
    path("login/", auth_views.LoginView.as_view(template_name="tours/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("bookings/", views.my_bookings, name="my_bookings"),
    path("bookings/<int:pk>/group-payment/<int:contribution_id>/", views.toggle_group_contribution, name="toggle_group_contribution"),
    path("book/<int:pk>/", views.book_package, name="book_package"),
    path("agency/", views.agency_dashboard, name="agency_dashboard"),
    path("agency/packages/new/", views.package_create, name="package_create"),
    path("agency/packages/<int:pk>/edit/", views.package_edit, name="package_edit"),
    path("agency/packages/<int:pk>/delete/", views.package_delete, name="package_delete"),
]
