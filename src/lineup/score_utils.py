from common.utils import (
    FR2_START_IDX,
    FR4_START_IDX,
    FR_RELAY_COUNT,
    INDIV_EVENT_COUNT,
    INDIV_SCORING,
    MR_EVENT_START_IDX,
    MR_POSITION_COUNT,
    MR_RELAY_COUNT,
    RELAY_COUNT,
    RELAY_SCORING,
)

"""
utils for scoring a dual meet from two solved lineups
"""

MAX_SCORING_RELAYS = 2  # NFHS: a team may score at most two relays in one event
RELAY_SIZE = 4


def assign_points(entries, scoring, max_scoring_per_team=None):
    """
    Award dual-meet points for one event.

    Args:
        entries: list of (time, team) with team in {"home", "opp"}.
                 Faster time places higher. Missing/None times are ignored.
        scoring: dict place -> points, e.g. INDIV_SCORING or RELAY_SCORING
        max_scoring_per_team: if set, only that many finishers per team can score
                              (relays: 2). Extra finishers still occupy their place
                              but add 0 points.

    Returns:
        (home_score, opp_score)
    """
    cleaned = [(time, team) for time, team in entries if time is not None]
    cleaned.sort(key=lambda item: item[0])

    home_score = 0.0
    opp_score = 0.0
    scored_count = {"home": 0, "opp": 0}

    i = 0
    place = 1
    while i < len(cleaned):
        j = i + 1
        while j < len(cleaned) and cleaned[j][0] == cleaned[i][0]:
            j += 1

        tied = j - i
        pot = sum(scoring.get(place + k, 0) for k in range(tied))
        share = pot / tied

        for k in range(i, j):
            team = cleaned[k][1]
            if max_scoring_per_team is not None and scored_count[team] >= max_scoring_per_team:
                continue
            if team == "home":
                home_score += share
            else:
                opp_score += share
            scored_count[team] += 1

        place += tied
        i = j

    return home_score, opp_score


def _relay_time(grid, times, event_idxs):
    """
    Sum the times of swimmers entered in the given relay slots.
    Returns None if the relay is not a full 4-person entry.
    """
    total = 0.0
    count = 0
    for event_idx in event_idxs:
        for s in range(len(grid)):
            if grid[s][event_idx] == 1:
                time = times[s][event_idx]
                if time is None:
                    return None
                total += time
                count += 1
    if count != RELAY_SIZE:
        return None
    return total


def score_meet(home_grid, home_times, opp_grid, opp_times):
    """
    Score a dual meet from two lineups.

    Args:
        grids: n x 26, grid[s][e] is 0/1 if swimmer s is entered in slot e
        times: n x 26, times[s][e] is that swimmer's time for slot e
        Home and opponent may have different numbers of swimmers (different n).

    Returns:
        (home_score, opp_score)
    """
    home_score = 0.0
    opp_score = 0.0

    ## individual events
    for event_idx in range(INDIV_EVENT_COUNT):
        entries = []
        for s in range(len(home_grid)):
            if home_grid[s][event_idx] == 1:
                entries.append((home_times[s][event_idx], "home"))
        for s in range(len(opp_grid)):
            if opp_grid[s][event_idx] == 1:
                entries.append((opp_times[s][event_idx], "opp"))
        home_pts, opp_pts = assign_points(entries, INDIV_SCORING)
        home_score += home_pts
        opp_score += opp_pts

    ## free relays: each letter is one column (200 FR A/B/C, then 400 FR A/B/C)
    fr_starts = (FR2_START_IDX, FR4_START_IDX)
    for start in fr_starts[:FR_RELAY_COUNT]:
        entries = []
        for letter in range(RELAY_COUNT):
            event_idx = start + letter
            home_time = _relay_time(home_grid, home_times, [event_idx])
            opp_time = _relay_time(opp_grid, opp_times, [event_idx])
            if home_time is not None:
                entries.append((home_time, "home"))
            if opp_time is not None:
                entries.append((opp_time, "opp"))
        home_pts, opp_pts = assign_points(entries, RELAY_SCORING, MAX_SCORING_RELAYS)
        home_score += home_pts
        opp_score += opp_pts

    ## medley relays: each letter is 4 consecutive slots
    for relay_event in range(MR_RELAY_COUNT):
        entries = []
        for letter in range(RELAY_COUNT):
            start = MR_EVENT_START_IDX + (relay_event * RELAY_COUNT + letter) * MR_POSITION_COUNT
            legs = range(start, start + MR_POSITION_COUNT)
            home_time = _relay_time(home_grid, home_times, legs)
            opp_time = _relay_time(opp_grid, opp_times, legs)
            if home_time is not None:
                entries.append((home_time, "home"))
            if opp_time is not None:
                entries.append((opp_time, "opp"))
        home_pts, opp_pts = assign_points(entries, RELAY_SCORING, MAX_SCORING_RELAYS)
        home_score += home_pts
        opp_score += opp_pts

    return home_score, opp_score
