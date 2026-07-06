"""A place on the map, indexed by geohash for prefix-based proximity search."""

from django.db import models

from apps.geo.algorithms import encode

GEOHASH_PRECISION = 12


class Place(models.Model):
    name = models.CharField(max_length=200)
    lat = models.FloatField()
    lng = models.FloatField()
    # The whole point: a plain indexed CharField. Proximity search becomes a
    # prefix range scan on this index — no PostGIS required.
    geohash = models.CharField(
        max_length=GEOHASH_PRECISION, db_index=True, editable=False
    )

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        self.geohash = encode(self.lat, self.lng, GEOHASH_PRECISION)
        super().save(*args, **kwargs)
