# settings that change how the API starts


# demo data: off by default on postgres, on by default on local sqlite, and SEED_DEMO overrides both
def test_seed_demo_setting(monkeypatch):
    from backend import main

    monkeypatch.delenv("SEED_DEMO", raising=False)
    monkeypatch.setattr(main, "is_postgres", lambda: True)
    assert not main.should_seed_demo()  # a server database gets no demo accounts unless asked
    # asked for it on postgres -> yes
    monkeypatch.setenv("SEED_DEMO", "true")
    assert main.should_seed_demo()
    # sqlite but turned off -> no
    monkeypatch.setattr(main, "is_postgres", lambda: False)
    monkeypatch.setenv("SEED_DEMO", "false")
    assert not main.should_seed_demo()
    monkeypatch.delenv("SEED_DEMO")
    assert main.should_seed_demo()  # local SQLite: demo data as before
