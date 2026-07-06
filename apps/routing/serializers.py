from rest_framework import serializers

from apps.routing.models import Node


class NodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Node
        fields = ["id", "name", "lat", "lng"]
