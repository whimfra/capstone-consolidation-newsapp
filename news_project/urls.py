"""URL configuration for the news_project Django project."""

from django.contrib import admin
from django.urls import path, include
from rest_framework.authtoken.views import obtain_auth_token


urlpatterns = [
    path('admin/', admin.site.urls),

    # Main app routes
    path('', include('news_app.urls')),

    # Token authentication endpoint
    path('api/token/', obtain_auth_token),
]
