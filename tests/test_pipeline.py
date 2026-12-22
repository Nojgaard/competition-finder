from datetime import date, timedelta

from competition_finder.models import Competition
from competition_finder.pipeline import UNDATED_GRACE, is_expired, merge, sort_by_deadline

TODAY = date(2027, 1, 10)
LATER = date(2027, 1, 20)


def competition(title="Vind en barnevogn", url="https://a.example/1", **fields):
    return Competition(title=title, url=url, source="test", **fields)


# Deduplication


def test_same_link_is_one_competition_despite_tracking_and_www():
    merged = merge(
        [],
        [
            competition(url="https://a.example/1"),
            competition("Barnevogn!", url="http://www.a.example/1/?utm_source=x&fbclid=y#top"),
        ],
        TODAY,
    )
    assert len(merged) == 1


def test_other_query_parameters_tell_links_apart():
    found = [
        competition("A", url="https://a.example/?id=1"),
        competition("B", url="https://a.example/?id=2"),
    ]
    assert len(merge([], found, TODAY)) == 2


def test_same_title_and_organiser_on_different_links_is_one_competition():
    found = [
        competition("Vind en BARNEVOGN!", url="https://a.example/1", organiser="Butik"),
        competition("Vind en barnevogn", url="https://b.example/2", organiser="butik"),
    ]
    assert len(merge([], found, TODAY)) == 1


def test_same_title_and_deadline_with_one_organiser_missing_is_one_competition():
    found = [
        competition(url="https://a.example/1", deadline=LATER, organiser="Butik"),
        competition(url="https://b.example/2", deadline=LATER),
    ]
    assert len(merge([], found, TODAY)) == 1


def test_same_title_alone_is_not_enough():
    found = [competition(url="https://a.example/1"), competition(url="https://b.example/2")]
    assert len(merge([], found, TODAY)) == 2


def test_same_title_from_different_organisers_is_two_competitions():
    found = [
        competition(url="https://a.example/1", organiser="A", deadline=LATER),
        competition(url="https://b.example/2", organiser="B", deadline=LATER),
    ]
    assert len(merge([], found, TODAY)) == 2


def test_merging_fills_in_missing_details():
    found = [
        competition(organiser="Butik", prize_value=5000),
        competition(deadline=LATER),
    ]
    [merged] = merge([], found, TODAY)
    assert (merged.organiser, merged.prize_value, merged.deadline) == ("Butik", 5000, LATER)


def test_id_survives_a_changed_deadline_and_link_between_runs():
    [first] = merge([], [competition(organiser="Butik")], TODAY)
    tomorrow = TODAY + timedelta(days=1)
    [second] = merge(
        [first],
        [competition(url="https://b.example/2", organiser="Butik", deadline=LATER)],
        tomorrow,
    )
    assert second.id == first.id
    assert (second.first_seen, second.last_seen) == (TODAY, tomorrow)


def test_new_round_on_the_same_link_is_a_new_competition():
    [first] = merge([], [competition(deadline=TODAY)], TODAY)
    [second] = merge([first], [competition(deadline=LATER)], TODAY + timedelta(days=1))
    assert second.id != first.id


# Expiry


def test_deadline_day_itself_is_still_open():
    assert not is_expired(competition(deadline=TODAY), TODAY)
    assert is_expired(competition(deadline=TODAY - timedelta(days=1)), TODAY)


def test_expired_competitions_are_removed_from_both_state_and_findings():
    expired = competition(deadline=TODAY - timedelta(days=1))
    assert merge([expired], [expired], TODAY) == []


def test_undated_competition_expires_when_no_source_lists_it_any_more():
    undated = competition(last_seen=TODAY)
    assert not is_expired(undated, TODAY + UNDATED_GRACE)
    assert is_expired(undated, TODAY + UNDATED_GRACE + timedelta(days=1))


# Sorting


def test_sorts_by_deadline_with_undated_last():
    undated = competition("Uden frist")
    late = competition("Sen", deadline=LATER)
    soon_b = competition("B", deadline=TODAY)
    soon_a = competition("a", deadline=TODAY)
    assert sort_by_deadline([undated, late, soon_b, soon_a]) == [soon_a, soon_b, late, undated]
