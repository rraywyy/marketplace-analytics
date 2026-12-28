"""Печать проверенных HTML-отчётов через установленный Microsoft Edge."""
from playwright.sync_api import sync_playwright
from market.config import ROOT


def export():
    scripts = ROOT / "research"
    layout = (scripts / "paginate.js").read_text(encoding="utf-8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 940})
        page.emulate_media(media="print")
        for topic in ["products", "customers"]:
            html = ROOT / "reports" / f"{topic}_2023.html"
            page.goto(html.as_uri())
            page.add_style_tag(path=scripts / "print.css")
            gaps = page.evaluate(layout, topic)
            if min(gaps) <= 0 or len(gaps) != 5:
                raise RuntimeError(f"Проверьте разбивку на страницы в {html.name}")
            path = html.with_suffix(".pdf")
            page.pdf(path=path, prefer_css_page_size=True, print_background=True)
            print(path)
        browser.close()


if __name__ == "__main__":
    export()
