from skills.studypilot.scripts.orientation import prioritize_sections


def test_prioritizes_hint_matches_before_unmatched_sections():
    sections = ["Einleitung", "Prüfungsrelevant: Methoden", "Literatur"]
    hints = ["prüfung", "methoden"]

    assert prioritize_sections(sections, hints) == [
        "Prüfungsrelevant: Methoden",
        "Einleitung",
        "Literatur",
    ]


def test_preserves_input_order_for_equal_scores():
    sections = ["A", "B", "C"]

    assert prioritize_sections(sections, ["Wichtig"]) == ["A", "B", "C"]


def test_empty_sections_and_hints_are_handled():
    assert prioritize_sections(["", "   ", "Kapitel"], []) == ["Kapitel"]
    assert prioritize_sections([], ["Kapitel"]) == []
