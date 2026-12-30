from __future__ import annotations

import os
from dataclasses import dataclass
from getpass import getpass
from html import escape

from automatio import Automatio, AutomatioError, SearchResult
from markdown_it import MarkdownIt

KEYS_URL = "https://automatio.ai/integrations?tab=api-keys"

# The text comes from the web, and JupyterLab runs scripts in the output of a cell you ran.
# So no HTML from the text, no script links (the library refuses them) and no pictures loaded from elsewhere.
_markdown = MarkdownIt("commonmark", {"html": False}).enable("table").disable("image")

# IPython shows this instead of a long trace: the message already says what to do.
AutomatioError._render_traceback_ = lambda self: [f"AutomatioError: {self}"]

_client: Automatio | None = None


def _automatio() -> Automatio:
    global _client
    if _client is None:
        key = os.environ.get("AUTOMATIO_API_KEY") or getpass(f"Automatio API key (make one at {KEYS_URL}): ")
        client = Automatio(key)
        client.me()  # free: a wrong key fails here and is asked for again the next time
        _client = client
    return _client


@dataclass(frozen=True)
class Answer:
    """A task and its result. ``str(answer)`` is the result as Markdown."""

    id: str
    #: running, awaiting_input, completed, failed or cancelled
    status: str
    result: str | None

    def __str__(self) -> str:
        if self.result:
            return self.result
        if self.status == "running":
            return f'Still running. Look again later: task("{self.id}")'
        return f"No result, the task is {self.status}."

    def _repr_html_(self) -> str:
        return _markdown.render(str(self))


@dataclass(frozen=True)
class PageView:
    """A web page. ``content`` is Markdown."""

    url: str
    title: str | None
    content: str

    def __str__(self) -> str:
        return self.content

    def _repr_html_(self) -> str:
        return f"<h3>{escape(self.title or self.url)}</h3>{_markdown.render(self.content)}"


class SearchResults(list[SearchResult]):
    """A list of results with ``title``, ``url``, ``description`` and ``date``. ``pandas.DataFrame(results)`` takes it."""

    def _repr_html_(self) -> str:
        if not self:
            return "<p>No pages found.</p>"
        return "<ol>" + "".join(self._row(result) for result in self) + "</ol>"

    @staticmethod
    def _row(result: SearchResult) -> str:
        title = escape(result.title or result.url)
        if result.url.startswith(("https://", "http://")):
            title = f'<a href="{escape(result.url)}" target="_blank" rel="noopener noreferrer">{title}</a>'
        return f"<li>{title}<br>{escape(result.description or '')}</li>"


def ask(goal: str, *, max_wait: float = 600.0) -> Answer:
    """Give the agent a task in plain words and wait for its result."""
    client = _automatio()
    started = client.start_task(goal)
    print(f'Task started. If you stop waiting, it keeps running: task("{started.id}")')
    return _answer(client.wait_for_task(started.id, max_wait=max_wait))


def task(task_id: str) -> Answer:
    """Look at a task that was started before."""
    return _answer(_automatio().get_task(task_id))


def search(query: str, *, country: str | None = None, language: str | None = None) -> SearchResults:
    """Search the web."""
    return SearchResults(_automatio().search(query, country=country, language=language))


def read(url: str) -> PageView:
    """Read one web page."""
    page = _automatio().read_page(url)
    return PageView(url=page.url, title=page.title, content=page.content)


def _answer(found) -> Answer:
    return Answer(id=found.id, status=found.status, result=found.result)
