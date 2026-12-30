"""Clicks through the extension in a real JupyterLab: button, dialog, new cell, answer of the kernel.

Runs with a made-up key, so the API must refuse the call. That shows the way from the button to the API and back.
"""

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

PORT, TOKEN = 8899, "test"
shots = Path("shots")
shots.mkdir(exist_ok=True)
root = Path(tempfile.mkdtemp())
notebook = {"cells": [], "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"}}, "nbformat": 4, "nbformat_minor": 5}
(root / "test.ipynb").write_text(json.dumps(notebook))
server = subprocess.Popen(
    [sys.executable, "-m", "jupyterlab", "--no-browser", f"--port={PORT}", f"--IdentityProvider.token={TOKEN}", f"--ServerApp.root_dir={root}"],
    env={**os.environ, "AUTOMATIO_API_KEY": "made-up"},
)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api")
            break
        except OSError:
            time.sleep(1)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        # A slow disk: the button is there before the notebook's content is. The new cell must survive the loading.
        def slow(route):
            time.sleep(4)
            route.continue_()

        page.route("**/api/contents/test.ipynb?**content=1**", slow)
        page.goto(f"http://127.0.0.1:{PORT}/lab/tree/test.ipynb?token={TOKEN}")
        button = page.get_by_role("button", name="Automatio")
        expect(button).to_be_visible(timeout=60_000)
        button.click()
        dialog = page.get_by_role("dialog")
        dialog.locator("select").select_option("search")
        text = 'opening "hours" \\ of libraries\nin Tallinn 📚'
        dialog.locator("textarea").fill(text)
        page.screenshot(path=shots / "dialog.png")
        dialog.get_by_role("button", name="Add and run the cell").click()
        output = page.locator(".jp-OutputArea-output").last
        expect(output).to_contain_text("AutomatioError", timeout=60_000)
        assert len(output.inner_text().splitlines()) < 4, output.inner_text()
        assert page.locator(".jp-Notebook .jp-Cell").count() == 1  # the empty cell was used
        page.screenshot(path=shots / "refused.png")
        source = page.evaluate("Array.from(document.querySelectorAll('.jp-Notebook .cm-content')).map(e => e.innerText).join('\\n---\\n')")
        assert "from jupyterlab_automatio import search" in source, source
        call = next(line for line in source.splitlines() if line.startswith("results = search("))
        assert eval(call.removeprefix("results = search").strip()) == text, call
        # The same from the command palette.
        page.keyboard.press("Escape")
        page.keyboard.press("Control+Shift+C")
        palette = page.locator("#modal-command-palette, .lm-CommandPalette").last
        palette.locator("input").fill("Automatio")
        expect(page.get_by_text("Automatio: Read a web page")).to_be_visible(timeout=20_000)
        browser.close()
    print("browser test passed")
finally:
    server.terminate()
    server.wait(20)
