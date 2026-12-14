import subprocess
from pathlib import Path

from scripts.memory.memory import HashingEmbedder, load_tree, recall, remember


def test_recall_ranks_related_memory_before_unrelated(tmp_path):
    db_path = tmp_path / "memory.sqlite"
    embedder = HashingEmbedder()
    remember(db_path, "Äpfel sind rote Früchte und schmecken süß.", "essen", embedder)
    remember(
        db_path,
        "Quantencomputer nutzen Qubits für Berechnungen.",
        "technik",
        embedder,
    )

    results = recall(db_path, "rote Äpfel schmecken süß", embedder)

    assert results[0].topic == "essen"
    assert results[0].text == "Äpfel sind rote Früchte und schmecken süß."
    assert results[0].similarity > results[1].similarity


def test_recall_on_empty_database_returns_empty_list(tmp_path):
    results = recall(tmp_path / "empty.sqlite", "nichts gespeichert", HashingEmbedder())

    assert results == []


def test_load_tree_reads_demo_file_as_relative_topic_and_utf8_text():
    memory_dir = Path(__file__).parents[1] / "memory"

    loaded = load_tree(memory_dir)

    assert loaded == [
        (
            "example/example-topic",
            (memory_dir / "example/example-topic.md").read_text(encoding="utf-8"),
        )
    ]
    assert "Gedächtnis-Baum" in loaded[0][1]


def test_remember_and_recall_preserve_umlauts(tmp_path):
    db_path = tmp_path / "umlauts.sqlite"
    text = "Größe, Äpfel und Überflüge bleiben unverändert."
    embedder = HashingEmbedder()
    remember(db_path, text, "beispiel", embedder)

    result = recall(db_path, "Äpfel und Größe", embedder)[0]

    assert result.text == text


def test_recall_returns_at_most_k_matches(tmp_path):
    db_path = tmp_path / "limited.sqlite"
    embedder = HashingEmbedder()
    remember(db_path, "eins zwei", "a", embedder)
    remember(db_path, "zwei drei", "b", embedder)

    assert len(recall(db_path, "zwei", embedder, k=1)) == 1
    assert recall(db_path, "zwei", embedder, k=0) == []


def test_gitignore_allows_demo_and_ignores_private_memory():
    repository = Path(__file__).parents[1]
    demo = subprocess.run(
        ["git", "check-ignore", "--no-index", "-q", "--", "memory/example/example-topic.md"],
        cwd=repository,
        check=False,
    )
    private = subprocess.run(
        ["git", "check-ignore", "--no-index", "-q", "--", "memory/private/notes.md"],
        cwd=repository,
        check=False,
    )

    assert demo.returncode == 1
    assert private.returncode == 0
