# Techno Economic Diffusion

A research guide to techno economic diffusion (T-ED): how a technology spreads through an economy and turns into national power. It explains the ideas of Paul Kennedy and Jeffrey Ding, reads two companion papers through them, and gives students questions, measures and sources for their own work. Prepared for the Statecraft Simulations Group. Made by Ben Petrihos, Founding Fellow and White Cell Lead.

- **Read it online:** <https://blpetrihos-hub.github.io/techno-economic-diffusion/>
- **The brief it is built around:** [Techno_Economic_Diffusion_Brief.pdf](Techno_Economic_Diffusion_Brief.pdf)
- **The numbers behind every chart:** [data/data.json](data/data.json)
- **Companion papers:** [Technology Policy as Statecraft](https://blpetrihos-hub.github.io/technology-policy-net-assessment/) and [Aid and Investment as Statecraft](https://blpetrihos-hub.github.io/foreign-assistance-fdi-assessment/)

> This is an independent research guide. It has not been reviewed, published or endorsed by the Gates Global Policy Center or William & Mary.

## What is in the guide

| Section | What it holds |
|:--|:--|
| In brief; 1 How to use this guide | Five takeaways, three ways in, and the two companion papers |
| 2 to 5 | The idea, Kennedy, Ding, and how the two fit together. These follow the brief closely. Figure 2 is an illustration with sliders, not data |
| 6 What the companion papers show | Five charts and a table drawn from the companion papers, each tied to one link of the chain from invention to power |
| 7 Research toolkit | Research questions, a step-by-step method, what to measure and where to find it, notes for simulation design, common mistakes |
| 8 to 10 | Key terms, an annotated reading list, and the limits of the guide. Each of these sections also carries an illustration |
| Sources | Every source, numbered in the order it is first cited, with how it was checked, beside an illustration of the record |

## What is in this folder

| Path | What it holds |
|:--|:--|
| `index.html`, `assets/`, `data/`, the PDF | The built website, served by GitHub Pages |
| `source/content/body.html` | The text of the guide |
| `source/content/sources.json` | The sources, cited in the text by key |
| `source/content/Techno_Economic_Diffusion_Brief.pdf` | The four-page brief |
| `source/data/make_data.py` | The figures taken from the companion papers, with checks that they add up; writes `data.json` |
| `source/site/` | The page template, styles and scripts. `charts.js` draws the charts and the illustration; `make_card.py` draws the picture shown when the link is shared; `img/` holds the illustrations |
| `source/build.py` | Builds the website from the files above |

## Where the numbers come from

The guide adds no new data. Every number is copied from one of the two companion papers, which name the official source of each.

- **From *Technology Policy as Statecraft*** (information as of December 4, 2026): shares of world research and development spending (National Science Board), CHIPS Act appropriations and status (Congressional Research Service, Government Accountability Office), China's share of mineral refining (International Energy Agency), investment in strategic sectors (UNCTAD), Chinese official finance (AidData). These are typed into `make_data.py` with the figure or section they were taken from.
- **From *Aid and Investment as Statecraft*** (information as of December 11, 2026): US foreign assistance 1946–2025 (ForeignAssistance.gov) and what US companies own abroad (Bureau of Economic Analysis). `make_data.py` reads these from that paper's own data file, `../foreign-assistance-fdi-assessment/data/data.json`, so the two sites cannot disagree.

The account of Kennedy follows the brief. The account of Ding follows the brief, the publisher's description of his book and the abstracts of his two articles. Works outside the brief and the companion papers are described from their abstracts or publishers' descriptions, and the Sources section says so for each.

The illustrations and the title emblem were made for this guide. They are illustrations, and they show no real place. The emblem sits with the title: a workshop, a path, a factory, a farm and a clinic. From a tablet width up, each section illustration sits beside the opening of its section, and the figures below it use the full width. The key terms, the reading list, the limits and the sources stay beside their pictures, and those lists use the width up to the picture, because those sections are lists rather than charts. On a phone each picture sits with the opening of its section, shown in full. Two further drawings sit beside the overstretch warning and the note on diffusion across borders, and the text beside them stays clear of the drawing. Figure 1 keeps its three steps side by side whenever the figure itself is wide enough.

## Building it

Python 3.10 or later. The website itself needs nothing else. The share picture needs Pillow.

```
cd source
python data/make_data.py     # the figures, with checks that they add up
python site/make_card.py     # optional: the share picture
python build.py              # the website, written into this folder
```

The build stops if:

- the text cites a source that is not listed, or a source is listed and never cited;
- a figure quoted in the text does not match the data (twenty-one are recomputed on every build);
- a cross-reference or a link inside the page points to a place that does not exist;
- the figures or tables are numbered out of order.

It also numbers the sections and the sources, fills in every cross-reference, and writes the table under each chart from the same numbers the chart draws.

The website sets no cookies, uses no trackers and loads nothing from other servers. It carries a `noindex` tag, like its companions: it can be reached by link and is kept out of search results. Remove the tag in `source/site/template.html` to allow indexing.
