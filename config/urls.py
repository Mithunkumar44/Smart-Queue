from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,TokenBlacklistView
)

urlpatterns = [
    path('admin/', admin.site.urls),

    path('api/auth/', include('accounts.urls')),

    path('api/auth/login/', TokenObtainPairView.as_view()),
    path('api/auth/refresh/', TokenRefreshView.as_view()),
    path('api/auth/logout/',TokenBlacklistView.as_view(),name='token_blacklist'),
    path('api/organizations/',include('organizations.urls')),
    path('api/branches/', include('branches.urls')),
    path('api/services/', include('services.urls')),
    path('api/appointments/', include('appointments.urls')),
]