from django.urls import path
from simulator.views import (
    AnalyticsSummaryAPIView,
    CustomSimulateAPIView,
    RandomSimulateAPIView,
    RosterListAPIView,
    SimulationHistoryAPIView,
)

urlpatterns = [
    path("roster/", RosterListAPIView.as_view(), name="roster-list"),
    path("simulate/random/", RandomSimulateAPIView.as_view(), name="simulate-random"),
    path("simulate/custom/", CustomSimulateAPIView.as_view(), name="simulate-custom"),
    path("history/", SimulationHistoryAPIView.as_view(), name="simulation-history"),
    path("analytics/", AnalyticsSummaryAPIView.as_view(), name="simulation-analytics"),
]
