from django.contrib import admin

from apps.routing.models import Edge, Node


@admin.register(Node)
class NodeAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "lat", "lng")


@admin.register(Edge)
class EdgeAdmin(admin.ModelAdmin):
    list_display = ("id", "source", "target", "weight")
    list_select_related = ("source", "target")
