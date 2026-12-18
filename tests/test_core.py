from obs.cardinality import clean_labels, normalise_route
from obs.sampling import Sampler
from obs.scrub import scrub


def test_scrub_patterns():
    assert "[REDACTED:email]" in scrub("user a.b@example.com failed")
    assert "[REDACTED:card]" in scrub("card 4111 1111 1111 1111 declined")
    assert "[REDACTED:bearer]" in scrub("Authorization: Bearer abcdefghijklmnop12345")
    assert "[REDACTED:aws_key]" in scrub("key AKIAABCDEFGHIJKLMNOP leaked")
    assert scrub("password=hunter2 next") == "password=[REDACTED:password] next"
    assert scrub("plain line") == "plain line"


def test_route_normalisation_and_label_allowlist():
    assert normalise_route("/users/12345/orders/9?x=1") == "/users/:id/orders/:id"
    assert normalise_route("/o/123e4567-e89b-12d3-a456-426614174000") == "/o/:id"
    assert clean_labels({"service": "api", "request_id": "abc", "route": "/u/7"}) == {"service": "api", "route": "/u/:id"}


def test_sampler_keeps_errors_and_bounds_volume():
    s = Sampler(budget_per_sec=100)
    kept = sum(s.keep("info", 1) for _ in range(1000))
    assert kept < 300
    assert all(s.keep("error", 1) for _ in range(500))
    assert s.keep("info", 2)                     # new second resets the budget
