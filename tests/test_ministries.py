from scripts import ministries as mn


def _stub_registry(log=None):
    def mk(tag):
        def w(subtask, context):
            if log is not None:
                log.append((tag, subtask, sorted(context)))
            return f"{tag}:{subtask}"

        return w

    return {"llm": mk("LLM"), "knowledge": mk("WIKI"), "papers": mk("PAPER")}


# --- Routing --------------------------------------------------------------


def test_route_ministry_papers():
    assert mn.route_ministry("Finde Studien zu E-Government") == "papers"
    assert mn.route_ministry("Fasse das Paper zusammen") == "papers"


def test_route_ministry_knowledge():
    assert mn.route_ministry("Was ist Föderalismus") == "knowledge"
    assert mn.route_ministry("Gib mir die Definition von Subsidiarität") == "knowledge"


def test_route_ministry_default_llm():
    assert mn.route_ministry("Entwirf eine Gliederung für mein Essay") == "llm"


def test_route_ministry_custom_default():
    assert mn.route_ministry("irgendwas", default="knowledge") == "knowledge"


# --- Dispatch -------------------------------------------------------------


def test_dispatch_picks_right_ministry():
    reg = _stub_registry()
    assert mn.dispatch("Was ist X", {}, registry=reg) == "WIKI:Was ist X"
    assert mn.dispatch("Studien zu Y", {}, registry=reg) == "PAPER:Studien zu Y"
    assert mn.dispatch("mach etwas", {}, registry=reg) == "LLM:mach etwas"


def test_dispatch_falls_back_to_llm_when_name_missing():
    reg = {"llm": lambda s, c: "nur-llm"}
    # Router sagt 'knowledge', aber die Registry hat nur 'llm' -> Fallback.
    assert mn.dispatch("Was ist X", {}, registry=reg) == "nur-llm"


def test_make_dispatcher_returns_callable():
    reg = _stub_registry()
    worker = mn.make_dispatcher(registry=reg)
    assert worker("Was ist X", {}) == "WIKI:Was ist X"


# --- run_mns end-to-end (mit Stub-Registry, kein Netz) --------------------


def test_run_mns_routes_each_subtask_to_its_ministry():
    log: list = []
    reg = _stub_registry(log)
    result = mn.run_mns(
        "1. Was ist Public Management\n2. Finde Studien zu E-Government\n3. Entwirf eine Gliederung",
        registry=reg,
    )
    assert result["mode"] == "breadth"
    tags = {entry[0] for entry in log}
    assert tags == {"WIKI", "PAPER", "LLM"}
    # Kontext-Isolation: jeder Worker sah nur 'subtask'.
    assert all(entry[2] == ["subtask"] for entry in log)


def test_run_mns_depth_single_ministry():
    reg = _stub_registry()
    result = mn.run_mns("Erkläre ein zusammenhängendes Konzept", registry=reg)
    assert result["mode"] == "depth"
    assert result["output"].startswith("LLM:")
    assert result["verification"]["ok"] is True


# --- Echte Worker: graceful ohne Netz -------------------------------------


def test_llm_worker_unavailable(monkeypatch):
    import scripts.cockpit_server as cs

    monkeypatch.setattr(cs, "llm_enabled", lambda: False)
    assert mn.llm_worker("frag was", {}) == "[Ministerium LLM nicht erreichbar]"
