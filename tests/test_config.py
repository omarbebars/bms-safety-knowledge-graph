from bdt.config import get_settings


def test_default_provider_is_fake(monkeypatch) -> None:
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert get_settings().llm_provider == "fake"


def test_render_docs(tmp_path) -> None:
    from bdt.docs.render_docs import render_all

    files = render_all(tmp_path)
    assert len(files) == 4 + 10
    assert "4.25 V" in (tmp_path / "safety_goal_SG-1.md").read_text()
