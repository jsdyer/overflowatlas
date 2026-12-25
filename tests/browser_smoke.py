"""Exercise the built explorer at a project subpath in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import tempfile
import sys
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build import build


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "example-tool")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                import os
                browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"))
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.set_default_timeout(5000)
                base = f"http://127.0.0.1:{server.server_port}/example-tool/"
                for width in (1280,390,360,320,768,900):
                    page.set_viewport_size({"width":width, "height":1000})
                    page.goto(base)
                    page.wait_for_selector("#app")
                    links = page.locator('#files a[href^="./history/"]')
                    assert links.count() == 3
                    assert all(text == "Saved JSON" for text in links.all_text_contents())
                    assert all((ROOT / "dist" / link.get_attribute("href")).is_file() for link in links.all())
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
                    page.select_option("#year","2025")
                    assert "8.82 billion" in page.locator("#amount").inner_text()
                    assert "353 ML" in page.locator("#sew").inner_text()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
                    if width in (390,1280):
                        page.evaluate("window.scrollTo(0,0)")
                        page.screenshot(path=str(screenshots/f"width{width}.png"))
                    page.click("#precipitation")
                    page.locator("#chart button").filter(has_text="2022").click()
                    assert "677 mm" in page.locator("#rain").inner_text()
                    page.select_option("#outlet","1")
                    assert page.locator("#local table").is_visible()
                    page.fill("#q","Abercorn")
                    page.select_option("#report","2019")
                    assert "Unknown / 3" in page.locator("#results").inner_text()
                    page.select_option("#report","2020")
                    assert "0 of 3" in page.locator("#results").inner_text()
                    with page.expect_download() as info:
                        page.click("#fedCSV")
                    assert "Abercorn" in info.value.path().read_text()
                    page.fill("#q","<img onerror=alert(1)>")
                    assert not page.locator("#results article").count()
                assert not errors,errors
                browser.close()
            print("Browser checks passed")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
