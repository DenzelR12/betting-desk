"""Sweat rule scorer (Claude, Dec 20 2026). Pure functions, no API calls, no network.

Pregame: tag an Over leg BLOCK / CAUTION / CLEAN using only the flags that passed the backtests
(desk/sweat-test.md). Live: tag a leg ON PACE / WATCH / SWEAT from its in-game line.
Overs only. Unders were not tested; they get tag None.

Usage from the refresh code:
    from sweat_score import pregame_tag, live_tag
    pregame_tag(league='NBA', stat='pts', side='over', line=24.5, adj_proj=23.1, opp_def_pct=0.07, l10_median=25, abs_spread=6)
    live_tag(league='NBA', side='over', line=26.5, current=18, period=2, clock_min_left=8.9, minutes_played=28, exp_minutes=36)
"""

# Hit rates from the 2026-27 out of sample tests, shown next to each tag so the board can print them.
EVIDENCE = {
    'NBA': {'adj_proj_below_line': (43.6, 50.1), 'top10_opp_defense': (42.3, 47.1),
            'l10_median_below_line': (44.0, 49.0), 'spread_12plus': (43.0, 46.9),
            'sweat_at_half': 19.0, 'clean_at_half': 74.0},
    'NHL': {'adj_proj_below_line': (35.8, 47.3), 'l10_median_below_line': (37.7, 44.3),
            'toi_l5_down_2min': (33.9, 40.6), 'zero_sog_after_p1': 23.8, 'one_plus_after_p1': 62.3,
            'sweat_after_p2': 10.4, 'clean_after_p2': 64.4},
}


def pregame_tag(league, stat, side, line, adj_proj, l10_median=None, opp_def_pct=None, abs_spread=None,
                toi_season=None, toi_l5=None):
    """Return {'tag': 'BLOCK'|'CAUTION'|'CLEAN'|None, 'reasons': [...]}.

    adj_proj: season per game average x opponent allowed factor for that stat (NBA) or shots allowed factor (NHL).
    opp_def_pct: opponent's rank for allowing that stat as a percentile, 0 = stingiest. NBA only.
    BLOCK = no Over on a Power Play / Best Pick set. CAUTION = printed tag, no grade change.
    """
    if side.lower() != 'over':
        return {'tag': None, 'reasons': ['Unders not tested']}
    lg = league.upper()
    block, caution = [], []
    if adj_proj is not None and adj_proj < line:
        block.append(f'opponent adjusted projection {adj_proj:.1f} under line {line}')
    if lg == 'NBA':
        if opp_def_pct is not None and opp_def_pct <= 0.10:
            block.append(f'opponent top 10% defense for {stat}')
        if abs_spread is not None and abs_spread >= 12:
            caution.append(f'spread {abs_spread:g}, minutes risk')
        if l10_median is not None and l10_median < line:
            caution.append(f'L10 median {l10_median:g} under line')
    elif lg == 'NHL':
        if l10_median is not None and l10_median < line:
            caution.append(f'L10 median {l10_median:g} under line')
        if toi_season is not None and toi_l5 is not None and toi_season - toi_l5 >= 2:
            caution.append(f'TOI down {toi_season - toi_l5:.1f} min over L5')
    else:
        return {'tag': None, 'reasons': [f'{league} not tested']}
    tag = 'BLOCK' if block else 'CAUTION' if caution else 'CLEAN'
    return {'tag': tag, 'reasons': block + caution}


def live_tag(league, side, line, current, period, clock_min_left=None, minutes_played=None, exp_minutes=None):
    """Return {'tag': 'ON PACE'|'WATCH'|'SWEAT'|'HIT'|None, 'note': str}. Call at each period break or live refresh.

    NBA: checked from halftime on. Under 45% of the line at the half = SWEAT (19% hit). 50%+ = ON PACE (74%).
         After the half, SWEAT also fires when the needed per minute rate is over 1.3x his rate so far.
    NHL: 0 shots after the 1st = WATCH (24% hit). After the 2nd, under half the shots needed = SWEAT (10% hit).
    """
    if side.lower() != 'over':
        return {'tag': None, 'note': 'Unders not tested'}
    need = line + 0.5
    if current > line:
        return {'tag': 'HIT', 'note': 'cleared'}
    lg = league.upper()
    if lg == 'NBA':
        if period < 2 or (period == 2 and clock_min_left not in (None, 0)):
            return {'tag': None, 'note': 'check at halftime'}
        if period == 2:
            if current < 0.45 * line:
                return {'tag': 'SWEAT', 'note': f'{current:g} at half, under 45% of {line}. Legs like this hit 19%'}
            if current >= 0.5 * line:
                return {'tag': 'ON PACE', 'note': f'{current:g} at half. Legs like this hit 74%'}
            return {'tag': 'WATCH', 'note': f'{current:g} at half, borderline'}
        if minutes_played and exp_minutes and exp_minutes > minutes_played:
            rate = current / minutes_played
            req = (need - current) / (exp_minutes - minutes_played)
            mult = req / rate if rate > 0 else float('inf')
            tag = 'SWEAT' if mult > 1.3 else 'ON PACE' if mult <= 1.0 else 'WATCH'
            return {'tag': tag, 'note': f'needs {need - current:g} more, {mult:.2f}x his rate so far'}
        return {'tag': 'WATCH', 'note': 'no minutes data'}
    if lg == 'NHL':
        if period == 1:
            return {'tag': None, 'note': 'check after the 1st'}
        if period == 2:
            if current == 0:
                return {'tag': 'WATCH', 'note': '0 shots after the 1st. Legs like this hit 24%'}
            return {'tag': 'ON PACE', 'note': f'{current:g} after the 1st. Legs like this hit 62%'}
        if current < 0.5 * need:
            return {'tag': 'SWEAT', 'note': f'{current:g} after 2, needs {need - current:g} in the 3rd. Legs like this hit 10%'}
        return {'tag': 'ON PACE', 'note': f'{current:g} after 2. Legs like this hit 64%'}
    return {'tag': None, 'note': f'{league} not tested'}


if __name__ == '__main__':
    # Illustrative inputs only (not verified board data). Rancik is NCAAM, which these rules were not tested on.
    print('Rancik pregame', pregame_tag('NBA', 'pra', 'over', 26.5, adj_proj=25.0, opp_def_pct=0.05, l10_median=29, abs_spread=11.5))
    print('Rancik live', live_tag('NBA', 'over', 26.5, 18, period=4, minutes_played=28, exp_minutes=36))
    print('Makar 1st', live_tag('NHL', 'over', 3.5, 0, period=2))
    print('Makar after 2', live_tag('NHL', 'over', 3.5, 1, period=3))
