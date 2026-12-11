"""Write the PDF of the brief from the built page, using the page's own print styles.

    python build.py
    python site/make_pdf.py      # needs the playwright package and its Chromium

The PDF is saved next to the built page as docs/Aid_and_Investment_as_Statecraft.pdf.
"""
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "Aid_and_Investment_as_Statecraft.pdf"


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        # 816 px is a US letter page at 96 dpi; the charts are drawn at the width they will print at.
        page = await browser.new_page(viewport={"width": 816, "height": 1056})
        await page.emulate_media(media="print")
        await page.goto((ROOT / "docs" / "index.html").as_uri() + "?theme=light")
        await page.evaluate("window.dispatchEvent(new Event('resize'))")
        await page.wait_for_timeout(400)
        await page.pdf(path=str(OUT), format="Letter", print_background=True, prefer_css_page_size=True,
                       display_header_footer=True, header_template="<span></span>",
                       footer_template='<div style="width:100%;font-family:Segoe UI,Arial,sans-serif;font-size:7.5pt;color:#5b6573;padding:0 0.85in;display:flex;justify-content:space-between"><span>Aid and Investment as Statecraft</span><span class="pageNumber"></span></div>')
        await browser.close()
    print("wrote", OUT.name, f"({OUT.stat().st_size / 1024:.0f} KB)")


asyncio.run(main())
