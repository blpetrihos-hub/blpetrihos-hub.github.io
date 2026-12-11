# Aid and Investment as Statecraft

A historical assessment of US foreign assistance and foreign direct investment, 1946–2026: how the money is appropriated, how much has been spent, on what, and where it has gone.

- **Read it online:** <https://blpetrihos-hub.github.io/foreign-assistance-fdi-assessment/>
- **The numbers behind every chart:** [data/data.json](data/data.json)

> This is an independent research brief. It has not been reviewed, published or endorsed by the Gates Global Policy Center or William & Mary.

## What is here

| Path | What it holds |
|:--|:--|
| `index.html`, `assets/`, `data/` | The built website, served by GitHub Pages |
| `source/content/body.html` | The text of the brief |
| `source/content/sources.json` | The sources, cited in the text by key |
| `source/data/make_data.py` | The figures taken from the official sources, with checks that they add up; writes `data.json` |
| `source/site/` | The page template, styles and scripts. `charts.js` draws the charts |
| `source/build.py` | Builds the website from the files above |

## Sources of the data

- **Foreign assistance:** ForeignAssistance.gov summary files (country, US government sector, managing agency), dataset last updated December 2, 2026. Obligations, in constant fiscal year 2025 dollars unless stated.
- **Direct investment position:** Bureau of Economic Analysis, *Direct Investment by Country and Industry, 2025* (July 21, 2026).
- **Direct investment flows:** World Bank, World Development Indicators (updated November 11, 2026).
- **Appropriations:** Congressional Research Service reports R48624, R48956, R49353 and IF11515.

`make_data.py` stops if regional or category amounts do not sum to the yearly totals, if period totals do not match the yearly series, or if the investment tables do not sum to the published total.

## Building it

Python 3.10 or later; no other requirements.

```
cd source
python data/make_data.py
python build.py
```

The build writes `source/docs/`. Copy its contents to this folder to publish. It numbers the sources in the order they are cited, writes the table under each chart from the same numbers the chart draws, and stops if the text cites a source that is not listed or lists one that is never cited.

The website sets no cookies, uses no trackers and loads nothing from other servers.
