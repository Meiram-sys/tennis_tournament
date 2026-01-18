"""
Business logic services for rankings.
"""

from django.db import transaction
from django.db.models import F

from apps.accounts.models import User
from apps.tournaments.models import Tournament, Match
from apps.scores.models import Score
from .models import Ranking, GlobalRanking


class RankingService:
    """Service class for ranking operations."""

    # Points awarded for different rounds
    ROUND_POINTS = {
        'R128': 10,
        'R64': 25,
        'R32': 50,
        'R16': 100,
        'QF': 200,
        'SF': 400,
        'F': 800,
    }

    WINNER_BONUS = 500

    @staticmethod
    @transaction.atomic
    def update_ranking_after_match(match):
        """
        Update rankings after a match is completed.

        Args:
            match: Completed Match instance
        """
        if match.status != Match.Status.COMPLETED or not match.winner:
            return

        tournament = match.tournament
        winner = match.winner
        loser = match.player1 if match.player2 == winner else match.player2

        # Get or create rankings
        winner_ranking, _ = Ranking.objects.get_or_create(
            player=winner,
            tournament=tournament
        )
        loser_ranking, _ = Ranking.objects.get_or_create(
            player=loser,
            tournament=tournament
        )

        # Calculate points based on round
        round_points = RankingService.ROUND_POINTS.get(match.round, 50)

        # Update winner
        winner_ranking.wins += 1
        winner_ranking.points += round_points

        # Update loser
        loser_ranking.losses += 1
        loser_ranking.points += round_points // 4  # Participation points

        # Get score data if available
        score = Score.objects.filter(match=match, is_confirmed=True).first()
        if score and score.set_scores:
            for set_score in score.set_scores:
                winner_games = set_score.get('player1', 0) if winner == match.player1 else set_score.get('player2', 0)
                loser_games = set_score.get('player1', 0) if loser == match.player1 else set_score.get('player2', 0)

                if winner_games > loser_games:
                    winner_ranking.sets_won += 1
                    loser_ranking.sets_lost += 1
                else:
                    winner_ranking.sets_lost += 1
                    loser_ranking.sets_won += 1

                winner_ranking.games_won += winner_games
                winner_ranking.games_lost += loser_games
                loser_ranking.games_won += loser_games
                loser_ranking.games_lost += winner_games

        winner_ranking.save()
        loser_ranking.save()

        # Update positions
        RankingService.recalculate_positions(tournament)

    @staticmethod
    def recalculate_positions(tournament):
        """
        Recalculate positions for all players in a tournament.

        Args:
            tournament: Tournament instance
        """
        rankings = Ranking.objects.filter(tournament=tournament).order_by(
            '-points', '-wins', 'losses', '-sets_won'
        )

        for i, ranking in enumerate(rankings, 1):
            ranking.position = i
            ranking.save(update_fields=['position'])

    @staticmethod
    @transaction.atomic
    def finalize_tournament_rankings(tournament):
        """
        Finalize rankings when tournament ends.
        Awards bonus to tournament winner.

        Args:
            tournament: Completed Tournament instance
        """
        # Find the final match winner
        final_match = Match.objects.filter(
            tournament=tournament,
            round=Match.Round.FINAL,
            status=Match.Status.COMPLETED
        ).first()

        if final_match and final_match.winner:
            winner_ranking = Ranking.objects.filter(
                tournament=tournament,
                player=final_match.winner
            ).first()

            if winner_ranking:
                winner_ranking.points += RankingService.WINNER_BONUS
                winner_ranking.save()

        # Final position recalculation
        RankingService.recalculate_positions(tournament)

        # Update global rankings
        for ranking in Ranking.objects.filter(tournament=tournament):
            RankingService.update_global_ranking(ranking.player)

    @staticmethod
    @transaction.atomic
    def update_global_ranking(player):
        """
        Update global ranking for a player.

        Args:
            player: Player User instance
        """
        global_ranking, created = GlobalRanking.objects.get_or_create(player=player)

        # Aggregate from all tournament rankings
        player_rankings = Ranking.objects.filter(player=player)

        global_ranking.total_points = sum(r.points for r in player_rankings)
        global_ranking.total_wins = sum(r.wins for r in player_rankings)
        global_ranking.total_losses = sum(r.losses for r in player_rankings)
        global_ranking.tournaments_played = player_rankings.count()
        global_ranking.tournaments_won = player_rankings.filter(position=1).count()
        global_ranking.save()

        # Recalculate global positions
        RankingService.recalculate_global_positions()

    @staticmethod
    def recalculate_global_positions():
        """Recalculate positions for all global rankings."""
        rankings = GlobalRanking.objects.all().order_by(
            '-total_points', '-total_wins', 'total_losses'
        )

        for i, ranking in enumerate(rankings, 1):
            ranking.position = i
            ranking.save(update_fields=['position'])

    @staticmethod
    def get_tournament_leaderboard(tournament_id):
        """
        Get leaderboard for a tournament.

        Args:
            tournament_id: ID of the tournament

        Returns:
            QuerySet: Rankings ordered by position
        """
        return Ranking.objects.filter(
            tournament_id=tournament_id
        ).select_related('player').order_by('position')

    @staticmethod
    def get_global_leaderboard():
        """
        Get global leaderboard.

        Returns:
            QuerySet: Global rankings ordered by position
        """
        return GlobalRanking.objects.select_related('player').order_by('position')

    @staticmethod
    def get_player_rankings(player_id):
        """
        Get all rankings for a player.

        Args:
            player_id: ID of the player

        Returns:
            QuerySet: Player's tournament rankings
        """
        return Ranking.objects.filter(
            player_id=player_id
        ).select_related('tournament').order_by('-tournament__end_date')

    @staticmethod
    def initialize_tournament_rankings(tournament):
        """
        Initialize rankings for all players in a tournament.

        Args:
            tournament: Tournament instance
        """
        for player in tournament.players.all():
            Ranking.objects.get_or_create(
                player=player,
                tournament=tournament
            )
