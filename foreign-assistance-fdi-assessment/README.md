# Aid and Investment as Statecraft

A historical assessment of US foreign assistance and foreign direct investment, 1946–2026: how the money is appropriated, how much has been spent, on what, and where it has gone.

- **Read it online:** <https://blpetrihos-hub.github.io/foreign-assistance-fdi-assessment/>
- **PDF:** [Aid_and_Investment_as_Statecraft.pdf](Aid_and_Investment_as_Statecraft.pdf)
- **The numbers behind every chart:** [data/data.json](data/data.json)

> This is an independent research brief. It has not been reviewed, published or endorsed by the Gates Global Policy Center or William & Mary.

## What is here

| Path | What it holds |
|:--|:--|
| `index.html`, `assets/`, `data/`, the PDF | The built website and its PDF, served by GitHub Pages |
| `source/content/body.html` | The text of the brief |
| `source/content/sources.json` | The sources, cited in the text by key |
| `source/data/make_data.py` | The figures taken from the official sources, with checks that they add up; writes `data.json` |
| `source/site/` | The page template, styles and scripts. `charts.js` draws the charts; `make_card.py` draws the picture shown when the link is shared; `make_pdf.py` writes the PDF |
| `source/build.py` | Builds the website from the files above |

## Sources of the data

- **Foreign assistance:** ForeignAssistance.gov summary files (country, US government sector, managing agency), dataset last updated December 2, 2026. Obligations, in constant fiscal year 2025 dollars unless stated.
- **Direct investment position:** Bureau of Economic Analysis, *Direct Investment by Country and Industry, 2025* (July 21, 2026).
- **Direct investment flows:** World Bank, World Development Indicators (updated November 11, 2026).
- **Appropriations:** Congressional Research Service reports R48624, R48956, R49353 and IF11515.

`make_data.py` stops if regional or category amounts do not sum to the yearly totals, if period totals do not match the yearly series, or if the investment tables do not sum to the published total.

## Building it

Python 3.10 or later. The website itself needs nothing else. The share picture needs Pillow and the PDF needs Playwright with its Chromium.

```
cd source
python data/make_data.py     # the figures, with checks that they add up
python site/make_card.py     # optional: the share picture
python build.py              # the website, in source/docs/
python site/make_pdf.py      # optional: the PDF, from the built page's print styles
```

Copy the contents of `source/docs/` to this folder to publish.

The build stops if:

- the text cites a source that is not listed, or a source is listed and never cited;
- a figure quoted in the text does not match the data (forty are recomputed on every build);
- a link inside the page points to a place that does not exist.

It also numbers the sources in the order they are cited and writes the table under each chart from the same numbers the chart draws.

The website sets no cookies, uses no trackers and loads nothing from other servers.
