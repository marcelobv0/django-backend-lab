"""A directed, weighted graph stored in Postgres.

    Node  = a point on the map (name + lat/lng)
    Edge  = a one-way connection with a travel cost (metres)

Undirected roads are modelled as two Edges (A->B and B->A). Edge weights are the
haversine distance between the endpoints, which keeps the straight-line A*
heuristic admissible.
"""

from django.db import models


class Node(models.Model):
    name = models.CharField(max_length=100, unique=True)
    lat = models.FloatField()
    lng = models.FloatField()

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.name


class Edge(models.Model):
    source = models.ForeignKey(Node, related_name="edges_out", on_delete=models.CASCADE)
    target = models.ForeignKey(Node, related_name="edges_in", on_delete=models.CASCADE)
    weight = models.FloatField(help_text="Travel cost in metres.")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["source", "target"], name="uniq_edge_source_target"
            )
        ]

    def __str__(self) -> str:
        return f"{self.source_id} -> {self.target_id} ({self.weight:.0f} m)"
