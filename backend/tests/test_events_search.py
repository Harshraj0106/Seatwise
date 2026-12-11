import pytest

from tests.helpers import at, create_event

EVENTS = [
    # code, name, venue, category, days from now, price
    ("SUNBURN", "Sunburn Goa", "Vagator Beach, Goa", "concert", 3, 2500),
    ("HAMLET", "Hamlet", "Prithvi Theatre, Mumbai", "theatre", 6, 500),
    ("INDIE", "100% Indie Night", "Blue Frog, Mumbai", "concert", 8, 799),
    ("PYCON", "PyCon India", "NIMHANS Convention Centre, Bengaluru", "conference", 10, 999),
    ("IPL", "IPL Final", "Wankhede Stadium, Mumbai", "sports", 20, 1500),
]


@pytest.fixture
def catalogue(client, admin, clock):
    for code, name, venue, category, days, price in EVENTS:
        create_event(
            client, admin, code=code, name=name, venue=venue,
            category=category, starts_at=at(days=days), price=price,
        )
    # Noise that must never show up: a deleted event and one that has already started.
    gone = create_event(client, admin, code="SUNBURN-OLD", name="Sunburn Reloaded", starts_at=at(days=4))
    client.delete(f"/api/events/{gone['id']}", headers=admin)
    create_event(client, admin, code="EARLY", name="Sunrise Yoga", starts_at=at(minutes=30))
    clock.advance(hours=1)


def search(client, headers, **params):
    return client.get("/api/events/search", params=params, headers=headers)


def names(client, headers, **params):
    res = search(client, headers, **params)
    assert res.status_code == 200, res.text
    return [e["name"] for e in res.json()]


@pytest.mark.usefixtures("catalogue")
class TestFilters:
    def test_name_is_a_case_insensitive_partial_match(self, client, user):
        assert names(client, user, q="SUN") == ["Sunburn Goa"]

    def test_venue_is_a_case_insensitive_partial_match(self, client, user):
        assert names(client, user, venue="mumbai") == ["Hamlet", "100% Indie Night", "IPL Final"]

    def test_category_is_an_exact_match(self, client, user):
        assert names(client, user, category="theatre") == ["Hamlet"]

    def test_date_range_includes_both_ends(self, client, user):
        # PyCon starts exactly at date_to.
        res = names(client, user, date_from=at(days=6), date_to=at(days=10))
        assert res == ["Hamlet", "100% Indie Night", "PyCon India"]

    def test_price_range_includes_both_ends(self, client, user):
        assert names(client, user, min_price="799", max_price="1500") == [
            "100% Indie Night", "PyCon India", "IPL Final",
        ]

    def test_filters_combine(self, client, user):
        assert names(client, user, venue="mumbai", category="concert", max_price=1000) == ["100% Indie Night"]

    def test_no_filters_returns_every_upcoming_live_event(self, client, user):
        assert names(client, user) == [e[1] for e in EVENTS]

    def test_no_match_is_an_empty_list(self, client, user):
        assert names(client, user, q="cricket") == []

    def test_wildcard_characters_are_matched_literally(self, client, user):
        assert names(client, user, q="%") == ["100% Indie Night"]
        assert names(client, user, q="_") == []


@pytest.mark.parametrize(
    "params, field",
    [
        ({"min_price": "2000", "max_price": "1000"}, "max_price"),
        ({"date_from": at(days=9), "date_to": at(days=2)}, "date_to"),
        ({"category": "opera"}, "category"),
        ({"min_price": "-1"}, "min_price"),
        ({"date_from": "2030-06-05T10:00:00"}, "date_from"),  # no timezone
    ],
)
def test_bad_search_input_is_a_422(client, user, params, field):
    res = search(client, user, **params)

    assert res.status_code == 422
    assert [e["field"] for e in res.json()["errors"]] == [field]


def test_search_needs_a_token(client):
    assert client.get("/api/events/search").status_code == 401
