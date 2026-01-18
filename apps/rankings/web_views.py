"""
Template-based views for rankings.
"""

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required

from apps.tournaments.models import Tournament
from .models import GlobalRanking, Ranking


def global_rankings(request):
    """Display global player rankings."""
    rankings = GlobalRanking.objects.select_related('player').order_by('position', '-total_points')

    return render(request, 'rankings/global_ranking.html', {
        'rankings': rankings
    })


def tournament_rankings(request, tournament_id):
    """Display rankings for a specific tournament."""
    tournament = get_object_or_404(Tournament, pk=tournament_id)
    rankings = Ranking.objects.filter(tournament=tournament).select_related('player').order_by('position', '-points')

    return render(request, 'rankings/tournament_ranking.html', {
        'tournament': tournament,
        'rankings': rankings
    })


@login_required
def my_rankings(request):
    """Display current user's rankings across tournaments."""
    user = request.user

    # Get global ranking
    try:
        global_ranking = GlobalRanking.objects.get(player=user)
    except GlobalRanking.DoesNotExist:
        global_ranking = None

    # Get tournament rankings
    tournament_rankings = Ranking.objects.filter(player=user).select_related('tournament').order_by('-tournament__start_date')

    return render(request, 'rankings/my_rankings.html', {
        'global_ranking': global_ranking,
        'tournament_rankings': tournament_rankings
    })
