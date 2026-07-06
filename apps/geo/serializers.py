from rest_framework import serializers

from apps.geo.models import Place


class PlaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Place
        fields = ["id", "name", "lat", "lng", "geohash"]


class NearbyPlaceSerializer(PlaceSerializer):
    distance_m = serializers.FloatField(read_only=True)

    class Meta(PlaceSerializer.Meta):
        fields = [*PlaceSerializer.Meta.fields, "distance_m"]
