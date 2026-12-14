from skills.studypilot.scripts.flashcards import cards_to_tsv, text_to_cards


def test_text_to_cards_preserves_umlauts():
    cards = text_to_cards("Föderalismus: Aufteilung staatlicher Aufgaben")

    assert cards == [
        ("Was bedeutet Föderalismus?", "Aufteilung staatlicher Aufgaben")
    ]
    assert "Föderalismus" in cards_to_tsv(cards)


def test_text_to_cards_removes_duplicate_cards_case_insensitively():
    cards = text_to_cards(
        "Demokratie: Herrschaft des Volkes\n"
        "demokratie: Herrschaft des Volkes"
    )

    assert cards == [("Was bedeutet Demokratie?", "Herrschaft des Volkes")]


def test_empty_input_produces_empty_outputs():
    assert text_to_cards("") == []
    assert cards_to_tsv([]) == ""


def test_tsv_escapes_embedded_tabs_and_newlines():
    assert cards_to_tsv([("Frage\tA", "Antwort\nB")]) == "Frage A\tAntwort B"
