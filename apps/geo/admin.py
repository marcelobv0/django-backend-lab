from django.contrib import admin

from apps.geo.models import Place


@admin.register(Place)
class PlaceAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "lat", "lng", "geohash")
    search_fields = ("name", "geohash")
