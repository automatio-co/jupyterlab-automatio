"""Ask the Automatio agent, search the web and read pages from a notebook."""

from ._notebook import Answer, PageView, SearchResults, ask, read, search, task
from ._version import __version__

__all__ = ["Answer", "PageView", "SearchResults", "__version__", "ask", "read", "search", "task"]


def _jupyter_labextension_paths():
    return [{"src": "labextension", "dest": "@automatio-ai/jupyterlab-automatio"}]
