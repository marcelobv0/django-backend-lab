"""Seed a grid graph for the Dijkstra / A* demo."""

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.routing.grid import build_grid
from apps.routing.models import Edge, Node


class Command(BaseCommand):
    help = "Seed a grid of Nodes and (bidirectional) Edges."

    def add_arguments(self, parser):
        parser.add_argument("--rows", type=int, default=6)
        parser.add_argument("--cols", type=int, default=6)

    @transaction.atomic
    def handle(self, *args, **options):
        Edge.objects.all().delete()
        Node.objects.all().delete()

        nodes_data, edges_data = build_grid(options["rows"], options["cols"])

        nodes = Node.objects.bulk_create(Node(**n) for n in nodes_data)
        ids = [n.id for n in nodes]

        edges = []
        for i, j, weight in edges_data:
            edges.append(Edge(source_id=ids[i], target_id=ids[j], weight=weight))
            edges.append(Edge(source_id=ids[j], target_id=ids[i], weight=weight))
        Edge.objects.bulk_create(edges)

        sw, ne = ids[0], ids[-1]  # bottom-left to top-right corners
        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(nodes)} nodes and {len(edges)} directed edges.\n"
                f"Try:  /api/routing/dijkstra/?source={sw}&target={ne}\n"
                f"      /api/routing/astar/?source={sw}&target={ne}"
            )
        )
