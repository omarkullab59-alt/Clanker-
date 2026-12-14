import socket

from scripts.preflight_checks import missing_variables, parse_assignments, port_is_free


def test_parse_assignments_skips_comments_and_keeps_empty_values():
    values = parse_assignments("# COMMENT=ignored\nNAME=value\nEMPTY=\n")

    assert values == {"NAME": "value", "EMPTY": ""}


def test_missing_variables_reports_only_names():
    missing = missing_variables(
        "FIRST=\nSECOND=\n# OPTIONAL=\n",
        "FIRST=secret-value\nSECOND=\n",
    )

    assert missing == ["SECOND"]
    assert "secret-value" not in " ".join(missing)


def test_missing_variables_accepts_nonempty_quoted_values():
    assert missing_variables("KEY=\n", "KEY='local-key'\n") == []


def test_port_check_detects_occupied_and_available_ports():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        occupied_port = listener.getsockname()[1]
        assert not port_is_free(occupied_port)

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        free_port = probe.getsockname()[1]
    assert port_is_free(free_port)
