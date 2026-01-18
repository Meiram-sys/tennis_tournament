"""
Serializers for rankings.
"""

from rest_framework import serializers

from apps.accounts.serializers import UserPublicSerializer
from .models import Ranking, GlobalRanking


class RankingSerializer(serializers.ModelSerializer):
    """Serializer for tournament rankings."""

    player = UserPublicSerializer(read_only=True)
    tournament_name = serializers.CharField(source='tournament.name', read_only=True)
    matches_played = serializers.ReadOnlyField()
    win_percentage = serializers.ReadOnlyField()

    class Meta:
        model = Ranking
        fields = [
            'id', 'player', 'tournament', 'tournament_name', 'position',
            'points', 'wins', 'losses', 'matches_played', 'win_percentage',
            'sets_won', 'sets_lost', 'games_won', 'games_lost',
            'created_at', 'updated_at'
        ]


class RankingListSerializer(serializers.ModelSerializer):
    """Serializer for ranking list."""

    player_name = serializers.CharField(source='player.username', read_only=True)
    matches_played = serializers.ReadOnlyField()

    class Meta:
        model = Ranking
        fields = [
            'id', 'player_name', 'position', 'points',
            'wins', 'losses', 'matches_played'
        ]


class GlobalRankingSerializer(serializers.ModelSerializer):
    """Serializer for global rankings."""

    player = UserPublicSerializer(read_only=True)

    class Meta:
        model = GlobalRanking
        fields = [
            'id', 'player', 'position', 'total_points',
            'total_wins', 'total_losses', 'tournaments_played',
            'tournaments_won', 'updated_at'
        ]


class GlobalRankingListSerializer(serializers.ModelSerializer):
    """Serializer for global ranking list."""

    player_name = serializers.CharField(source='player.username', read_only=True)

    class Meta:
        model = GlobalRanking
        fields = [
            'id', 'player_name', 'position', 'total_points',
            'total_wins', 'total_losses', 'tournaments_played'
        ]
