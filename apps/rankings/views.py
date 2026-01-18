"""
Views for rankings.
"""

from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny

from apps.accounts.permissions import IsOrganizer
from .models import Ranking, GlobalRanking
from .serializers import (
    RankingSerializer, RankingListSerializer,
    GlobalRankingSerializer, GlobalRankingListSerializer
)
from .services import RankingService


class TournamentLeaderboardView(generics.ListAPIView):
    """Get leaderboard for a tournament."""

    serializer_class = RankingListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return RankingService.get_tournament_leaderboard(self.kwargs['tournament_id'])


class GlobalLeaderboardView(generics.ListAPIView):
    """Get global leaderboard."""

    serializer_class = GlobalRankingListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return RankingService.get_global_leaderboard()


class PlayerRankingsView(generics.ListAPIView):
    """Get all rankings for a player."""

    serializer_class = RankingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        player_id = self.kwargs.get('player_id', self.request.user.id)
        return RankingService.get_player_rankings(player_id)


class MyRankingsView(generics.ListAPIView):
    """Get current user's rankings."""

    serializer_class = RankingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return RankingService.get_player_rankings(self.request.user.id)


class MyGlobalRankingView(APIView):
    """Get current user's global ranking."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            ranking = GlobalRanking.objects.get(player=request.user)
            return Response(GlobalRankingSerializer(ranking).data)
        except GlobalRanking.DoesNotExist:
            return Response({
                'message': 'No global ranking found.',
                'ranking': None
            })


class RankingDetailView(generics.RetrieveAPIView):
    """Get ranking details."""

    queryset = Ranking.objects.all()
    serializer_class = RankingSerializer
    permission_classes = [IsAuthenticated]


class InitializeTournamentRankingsView(APIView):
    """Initialize rankings for a tournament (organizer only)."""

    permission_classes = [IsOrganizer]

    def post(self, request, tournament_id):
        from apps.tournaments.models import Tournament

        try:
            tournament = Tournament.objects.get(id=tournament_id)
            RankingService.initialize_tournament_rankings(tournament)
            return Response({
                'message': 'Tournament rankings initialized.',
                'player_count': tournament.players.count()
            })
        except Tournament.DoesNotExist:
            return Response(
                {'error': 'Tournament not found.'},
                status=404
            )


class RecalculateRankingsView(APIView):
    """Recalculate rankings for a tournament (organizer only)."""

    permission_classes = [IsOrganizer]

    def post(self, request, tournament_id):
        from apps.tournaments.models import Tournament

        try:
            tournament = Tournament.objects.get(id=tournament_id)
            RankingService.recalculate_positions(tournament)
            return Response({'message': 'Rankings recalculated.'})
        except Tournament.DoesNotExist:
            return Response(
                {'error': 'Tournament not found.'},
                status=404
            )
