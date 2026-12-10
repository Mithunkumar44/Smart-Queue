from django.urls import path

from .views import (
    OrganizationRegisterView,
    PendingOrganizationsView,
    ApproveOrganizationView,
    RejectOrganizationView
)

urlpatterns = [

    path('register/',OrganizationRegisterView.as_view(),name='organization-register'),
    path('pending/',PendingOrganizationsView.as_view(),name='pending-organizations'),
    path('<int:pk>/approve/',ApproveOrganizationView.as_view(),name='approve-organization'),
    path('<int:pk>/reject/',RejectOrganizationView.as_view(),name='reject-organization'),

]