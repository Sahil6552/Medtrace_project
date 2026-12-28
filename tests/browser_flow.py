"""Optional Chromium check via Playwright. Run from the repository root."""
import os
import sys
import tempfile
import time
import subprocess
import socket
from urllib.request import urlopen
from playwright.sync_api import sync_playwright, expect


def wait_for_start(url):
    for _ in range(80):
        try:
            with urlopen(url,timeout=1) as res:
                if res.status==200:
                    return
        except OSError:
            time.sleep(.1)
    raise RuntimeError("The local test server did not start")


def run(url):
    with sync_playwright() as engine:
        browser=engine.chromium.launch()
        page=browser.new_page(viewport={"width":1340,"height":880})
        page.set_default_timeout(7000)
        errors=[]
        page.on("pageerror",lambda error:errors.append(str(error)))
        page.goto(url)
        page.locator("#quick").click()
        expect(page.locator("#meds article")).to_have_count(2)
        for check in page.locator("#meds input[type=checkbox]").all():
            check.check()
        expect(page.locator("#save")).to_be_enabled()
        page.locator("#meds .name").first.fill("Test Entry")
        expect(page.locator("#save")).to_be_disabled()
        page.locator("#meds input[type=checkbox]").first.check()
        page.locator("#ask").click()
        page.locator(".chips button").first.click()
        page.locator(".evidence").first.click()
        expect(page.locator(".highlight")).to_have_count(1)
        page.locator("#save").click()
        expect(page.locator("#records")).to_contain_text("Test Entry")
        for text in ["Lab report","Follow-up report"]:
            page.locator("#homeTab").click()
            page.locator("#sampleList").get_by_text(text,exact=True).click()
            expect(page.locator("#labs article")).to_have_count(4)
            for check in page.locator("#labs input[type=checkbox]").all():
                check.check()
            page.locator("#save").click()
            expect(page.locator("#records")).to_be_visible()
        page.locator("#compare").click()
        expect(page.locator("#contents")).to_contain_text("Change -0.5 AU/L")
        page.locator("#close").click()
        page.set_viewport_size({"width":390,"height":844})
        for tab in ["homeTab","reviewTab","savedTab","agendaTab"]:
            page.locator("#"+tab).click()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),tab
        assert not errors, errors
        browser.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as directory:
        with socket.socket() as test:
            test.bind(("127.0.0.1",0))
            port=test.getsockname()[1]
        env={**os.environ,"MEDTRACE_DB":directory+"/test.db","MEDTRACE_PORT":str(port),"MEDTRACE_OPEN":"0"}
        server=subprocess.Popen([sys.executable,"app.py"],env=env)
        try:
            base=f"http://127.0.0.1:{port}"
            wait_for_start(base)
            run(base)
        finally:
            server.terminate()
            server.wait(timeout=10)
