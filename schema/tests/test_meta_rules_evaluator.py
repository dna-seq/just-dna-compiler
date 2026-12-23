"""Three-valued evidence, including the distinction between no finding and no call."""

from just_dna_format.meta import evaluate_rule, evaluate_rules


def test_members_and_count() -> None:
    assert evaluate_rule([{"a": None}, {"b": False}]) == (False, set())
    assert evaluate_rule([{"a": None, "b": True}]) == (True, set())
    assert evaluate_rule([{"a": False, "b": None}]) == (None, {"b"})
    members: list[dict[str, bool | None]] = [{"a": True, "b": None}, {"a": True}]
    assert evaluate_rule(members, min_count=2) == (None, {"b"})
    assert evaluate_rule(members, min_count=3) == (False, set())
    assert evaluate_rule([*members, {"b": True}], min_count=2) == (True, set())


def test_order() -> None:
    unknown = (1, "green", evaluate_rule([{"rs12203592": None}]))
    brown = (2, "brown", evaluate_rule([{"rs12896399": True}]))
    green = (2, "green", brown[2])
    assert evaluate_rules([brown, unknown]) == (None, {"rs12203592"})
    assert evaluate_rules([green, unknown]) == ({"green"}, set())
    assert evaluate_rules([green, brown]) == ({"green", "brown"}, set())
    assert evaluate_rules([unknown], otherwise="none") == (None, {"rs12203592"})
    assert evaluate_rules([(1, "a", (False, set()))]) == (set(), set())
    assert evaluate_rules([], otherwise="none") == ({"none"}, set())


def test_count_uses_canonical_variant_keys() -> None:
    assert evaluate_rule([{"RS118203998": True}, {"rs118203998": True}], min_count=2) == (False, set())


def test_earlier_unknown_can_prevent_a_later_conflict() -> None:
    conflict: list[tuple[int, str, tuple[bool | None, set[str]]]] = [
        (2, label, (True, set())) for label in ("green", "brown")
    ]
    site = "rs12203592"
    for call, expected in [(True, {"green"}), (False, {"green", "brown"}), (None, None)]:
        earlier = (1, "green", evaluate_rule([{site: call}]))
        assert evaluate_rules([earlier, *conflict]) == (expected, {site} if call is None else set())
    duplicate = (2, "green", evaluate_rule([{site: None}]))
    assert evaluate_rules([duplicate, *conflict]) == ({"green", "brown"}, set())


def test_missing_sites_have_one_spelling_even_in_direct_evidence() -> None:
    site = "rs118203998"
    assert evaluate_rules([(1, "found", (None, {site.upper(), site}))]) == (None, {site})
    assert evaluate_rules(
        [(1, "found", (None, {site.upper()})), (2, "a", (True, set())), (2, "b", (True, set()))]
    ) == (None, {site})
