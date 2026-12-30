import httpx
import pandas
import pytest
from automatio import Automatio, SearchResult

import jupyterlab_automatio._notebook as notebook
from jupyterlab_automatio import Answer, PageView, SearchResults

ATTACK = (
    '<img src=x onerror=alert(1)> <script>alert(1)</script> [a](javascript:alert(1)) '
    "![b](https://example.com/pixel.png) [c]( &#106;avascript:alert(1) )\n\n[d]\n\n[d]: javascript:alert(1)"
)


@pytest.mark.parametrize("view", [Answer("1", "completed", ATTACK), PageView("https://a.example", ATTACK, ATTACK)])
def test_text_from_the_web_cannot_run_a_script(view):
    html = view._repr_html_()
    for tag in ("<img", "<script", 'href="javascript', 'href=" javascript', 'href="&#'):
        assert tag not in html


def test_search_results_are_escaped_and_only_link_to_web_addresses():
    html = SearchResults(
        [SearchResult("<b>x</b>", "javascript:alert(1)", "<script>"), SearchResult("ok", 'https://a.example/"><i>', None)]
    )._repr_html_()
    assert "<b>" not in html and "<script>" not in html and "<i>" not in html
    assert "javascript" not in html
    assert html.count("<a ") == 1


def test_an_answer_shows_its_markdown_and_an_unfinished_task_says_how_to_go_on():
    assert "<strong>Tallinn</strong>" in Answer("1", "completed", "**Tallinn**")._repr_html_()
    assert "<table>" in Answer("1", "completed", "|a|\n|-|\n|1|")._repr_html_()
    assert 'task("abc")' in str(Answer("abc", "running", None))
    assert "failed" in str(Answer("abc", "failed", None))


def test_results_make_a_table():
    frame = pandas.DataFrame(SearchResults([SearchResult("t", "https://a.example", "d", "2026-12-30")]))
    assert list(frame.columns) == ["title", "url", "description", "date"]


def test_a_refused_key_is_asked_for_again(monkeypatch):
    asked = []

    class Client:
        def __init__(self, key):
            self.key = key

        def me(self):
            if self.key == "wrong":
                raise RuntimeError("refused")

    monkeypatch.delenv("AUTOMATIO_API_KEY", raising=False)
    monkeypatch.setattr(notebook, "Automatio", Client)
    monkeypatch.setattr(notebook, "getpass", lambda prompt: asked.append(prompt) or ("wrong" if len(asked) == 1 else "right"))
    monkeypatch.setattr(notebook, "_client", None)
    with pytest.raises(RuntimeError):
        notebook._automatio()
    assert notebook._automatio().key == "right"
    notebook._automatio()
    assert len(asked) == 2


def test_a_task_goes_through_the_real_client(monkeypatch, capsys):
    def api(request):
        if request.method == "POST":
            return httpx.Response(202, json={"jobId": "abc", "status": "running"})
        return httpx.Response(200, json={"jobId": "abc", "status": "completed", "result": "**Tallinn**"})

    monkeypatch.setattr(notebook, "_client", Automatio("made-up", transport=httpx.MockTransport(api)))
    answer = notebook.ask("Capital of Estonia?")
    assert (answer.id, answer.status, str(answer)) == ("abc", "completed", "**Tallinn**")
    assert 'task("abc")' in capsys.readouterr().out
    assert notebook.task("abc") == answer
