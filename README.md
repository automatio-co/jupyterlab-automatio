# Automatio for JupyterLab

Ask an AI agent, search the web and read pages without leaving your notebook. The result is a normal cell with a normal Python variable, so you can go on working with it and run it again.

[Automatio](https://automatio.ai) is one AI agent for automation, coding and research, in one chat. This extension puts it into JupyterLab 4.

## Install

In JupyterLab open the Extension Manager, search for `jupyterlab-automatio` and install it, or:

```bash
pip install jupyterlab-automatio
```

Install it in the environment your notebook's kernel uses, then reload JupyterLab.

## Use it

Click **Automatio** in the toolbar of a notebook (or open the command palette and type Automatio), choose what to do and write it down. The extension adds a cell and runs it:

```python
from jupyterlab_automatio import ask

answer = ask("Which three heat pump makers led the German market in 2025? Name your sources.")
answer
```

You can write such cells yourself:

| Call | What you get |
|---|---|
| `ask("...")` | Gives the agent a task and waits for the result. `str(answer)` is the text as Markdown. |
| `search("...", country="de")` | A list of pages with title, address and preview. `pandas.DataFrame(results)` makes a table of it. |
| `read("https://...")` | The main content of one page. `page.content` is Markdown. |
| `task("id")` | Looks again at a task that was started before |

A task can take many minutes. `ask` waits up to 10 minutes (`max_wait`). If you stop the cell, the task keeps running, and `task("id")` gets its result later.

## Your key

Make a key at [automatio.ai/integrations](https://automatio.ai/integrations?tab=api-keys). An account starts free with 1,000 credits and no card. For `ask`, switch on agent runs for the key.

Set it as `AUTOMATIO_API_KEY` before you start JupyterLab. Without it, the first call asks for the key in a password field. It then stays in the memory of the kernel and is not saved in the notebook.

Calls spend credits of the key's owner. Prices are in the [API documentation](https://automatio.ai/api-docs).

## Text from the web

JupyterLab runs scripts that stand in the output of a cell. So this extension shows text from the web without HTML, without script links and without loading pictures from other sites.

## Development

```bash
pip install -e . jupyterlab
jupyter labextension develop . --overwrite
jlpm build
pytest
```

MIT licence. Questions: support@automatio.ai
