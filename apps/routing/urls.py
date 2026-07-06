from django.urls import path

from apps.routing.views import AStarView, DijkstraView, NodeListView

app_name = "routing"

urlpatterns = [
    path("nodes/", NodeListView.as_view(), name="nodes"),
    path("dijkstra/", DijkstraView.as_view(), name="dijkstra"),
    path("astar/", AStarView.as_view(), name="astar"),
]
