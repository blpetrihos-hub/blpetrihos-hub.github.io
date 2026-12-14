"""Build the website in docs/ from content/body.html, the data file, and the site/ assets.

    python data/make_data.py     # writes data/data.json and checks that the numbers add up
    python build.py              # writes docs/

The build numbers the sources in the order they are first cited, writes the contents list from the
headings, writes the table that sits under each chart from the same numbers the chart draws, and
stops if the text cites a source that is not in content/sources.json.
"""
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
DOCS = ROOT / "docs"
D = json.loads((ROOT / "data" / "data.json").read_text(encoding="utf-8"))
SOURCES = json.loads((ROOT / "content" / "sources.json").read_text(encoding="utf-8"))

META = dict(
    brand="Aid and Investment as Statecraft",
    title="Aid and Investment as Statecraft",
    shorttitle="US Foreign Assistance and Direct Investment, 1946–2026",
    subtitle="A historical assessment of US foreign assistance and foreign direct investment, 1946–2026: how the money is appropriated, how much has been spent, on what, and where it has gone.",
    status="Research brief",
    preparedfor="Prepared for the Statecraft Simulations Group, Robert M. Gates Initiative in American Statecraft.",
    disclaimer="This is an independent research brief. It has not been reviewed, published or endorsed by the Gates Global Policy Center or William &amp; Mary.",
    description="How US foreign assistance is appropriated, how much has been spent since 1946, on what and for whom, set beside US foreign direct investment. Nine charts drawn from official data.",
    page_url="https://blpetrihos-hub.github.io/foreign-assistance-fdi-assessment/",
    pdf_file="Aid_and_Investment_as_Statecraft.pdf",
    repo_url="https://github.com/blpetrihos-hub/blpetrihos-hub.github.io/tree/main/foreign-assistance-fdi-assessment",
)


NUM = ' class="num"'


def esc(s):
    return html.escape(str(s), quote=True)


def money(v, d=1):
    """Millions of dollars -> '$48.3 bn'."""
    return f"${v / 1000:,.{d}f} bn"


def n0(v):
    return f"{v:,.0f}"


# ---------------------------------------------------------------------------------------------------
# Tables written from the data
# ---------------------------------------------------------------------------------------------------
def table(caption, head, rows, num_cols=(), foot=None, tid=None, plain_first=False, label=None):
    """A captioned table in the site's table style. `num_cols` are right-aligned."""
    out = []
    if tid:
        out.append(f'<div id="{tid}" class="table-wrap" role="region" tabindex="0" aria-label="{esc(label or caption)}">')
    else:
        out.append('<div class="table-wrap" role="region" tabindex="0" aria-label="Data for the chart above">')
    out.append("<table>")
    if caption:
        out.append(f"<caption>{caption}</caption>")
    out.append("<thead><tr>" + "".join(
        f'<th{NUM if i in num_cols else ""}>{h}</th>' for i, h in enumerate(head)) + "</tr></thead>")
    out.append("<tbody>")
    for r in rows:
        cells = []
        for i, c in enumerate(r):
            cls = []
            if i in num_cols:
                cls.append("num")
            if i == 0 and plain_first:
                cls.append("plain")
            attr = f' class="{" ".join(cls)}"' if cls else ""
            cells.append(f'<td{attr} data-label="{esc(re.sub("<[^>]+>", "", head[i]))}">{c}</td>')
        out.append("<tr>" + "".join(cells) + "</tr>")
    out.append("</tbody>")
    if foot:
        out.append("<tfoot><tr>" + "".join(
            f'<td{NUM if i in num_cols else ""}>{c}</td>' for i, c in enumerate(foot)) + "</tr></tfoot>")
    out.append("</table></div>")
    return "\n".join(out)


def data_details(head, rows, num_cols):
    return ('<details class="viz-data"><summary>Show the data</summary>'
            + table(None, head, rows, num_cols, plain_first=True) + "</details>")


def trend_line():
    """Least-squares straight line through obligations in constant dollars, 1946-2025 (US$ million)."""
    v = [D["obl"][str(y)][1] for y in range(1946, 2026)]
    n = len(v)
    mx, my = (n - 1) / 2, sum(v) / n
    slope = sum((i - mx) * (y - my) for i, y in enumerate(v)) / sum((i - mx) ** 2 for i in range(n))
    fit = [my + slope * (i - mx) for i in range(n)]
    r2 = 1 - sum((y - f) ** 2 for y, f in zip(v, fit)) / sum((y - my) ** 2 for y in v)
    return dict(slope=slope, fit=fit, r2=r2)


def chart_tables():
    t = {}
    yrs = [str(y) for y in range(1946, 2026)]
    tr = trend_line()
    t["fa-trend"] = data_details(
        ["Fiscal year", "Not adjusted for inflation, US$ million", "Adjusted for inflation (2025 dollars), US$ million", "Linear trend, adjusted, US$ million"],
        [[y, n0(D["obl"][y][0]), n0(D["obl"][y][1]), n0(tr["fit"][i])] for i, y in enumerate(yrs)], (1, 2, 3))
    fy = [str(y) for y in range(1970, 2026)]
    t["fdi-flows"] = data_details(
        ["Year", "US companies investing abroad, US$ billion", "Foreign companies investing in the US, US$ billion"],
        [[y, f'{D["fdi_out"][y]:,.1f}'.replace("-", "−"), f'{D["fdi_in"][y]:,.1f}'] for y in fy], (1, 2))
    y21 = [str(y) for y in range(2001, 2026)]
    groups = [("Peace and security", [0]), ("Health", [2]), ("Humanitarian", [6]), ("Economic development", [4]),
              ("Democracy, rights, governance", [1]), ("Other", [3, 5, 7, 8])]
    t["fa-categories"] = data_details(
        ["Fiscal year"] + [g[0] for g in groups] + ["Total"],
        [[y] + [n0(sum(D["cat"][y][i] for i in g[1])) for g in groups] + [n0(sum(D["cat"][y]))] for y in y21],
        tuple(range(1, 8)))
    t["fa-agencies"] = data_details(
        ["Fiscal year", "USAID", "State", "Defense, incl. Army", "All other", "Total"],
        [[y, n0(D["ag"][y][0]), n0(D["ag"][y][2]), n0(D["ag"][y][1] + D["ag"][y][7]),
          n0(D["ag"][y][8] - D["ag"][y][0] - D["ag"][y][2] - D["ag"][y][1] - D["ag"][y][7]), n0(D["ag"][y][8])] for y in y21],
        (1, 2, 3, 4, 5))
    tot = D["usdia_total"]
    t["fdi-industry"] = data_details(
        ["Industry of the business owned abroad", "US$ million", "Share"],
        [[n, n0(v), f"{v / tot:.1%}"] for n, v in D["usdia_industry"]] + [["All industries", n0(tot), "100.0%"]], (1, 2))
    order = D["regions"]
    short = {"Europe and Eurasia": "Europe, Eurasia", "East Asia and Oceania": "East Asia, Oceania",
             "South and Central Asia": "South, Central Asia", "Middle East and North Africa": "Middle East, N. Africa",
             "Sub-Saharan Africa": "Sub-Saharan Africa", "Western Hemisphere": "Western Hemisphere", "World": "Worldwide"}
    t["fa-regions"] = data_details(
        ["Period"] + [short[r] for r in order] + ["Total"],
        [[e["label"]] + [n0(e["reg"][r]) for r in order] + [n0(e["total"])] for e in D["eras"]], tuple(range(1, 9)))
    t["fa-recent"] = data_details(
        ["Country", "FY2024, US$ million", "FY2025, US$ million", "Change"],
        [[n, n0(a), n0(b), f"{b / a - 1:+.0%}".replace("-", "−")] for n, a, b in D["recent"]], (1, 2, 3))
    t["fdi-hosts"] = data_details(
        ["Host", "US$ million", "Share of total"],
        [[n, n0(v), f"{v / tot:.1%}"] for n, v in D["usdia_hosts"]], (1, 2))
    return t


def named_tables():
    t = {}
    rows = []
    for name, desc, fy25, req, fy26 in D["titles"]:
        chg = "" if name == "Title VII" else f"{fy26 / fy25 - 1:+.1%}".replace("-", "−")
        rows.append([f"{name}. {desc}", f"{fy25:,.0f}".replace("-", "−"), "—" if req is None else f"{req:,.0f}".replace("-", "−"),
                     f"{fy26:,.0f}".replace("-", "−"), chg])
    tt = D["titles_total"]
    t["table-titles"] = table(
        "Table 1. Money Congress approved for fiscal year 2026, by title of the bill, against fiscal year 2025 and the President’s request (US$ million, not adjusted for inflation).",
        ["Title and what it funds", "FY2025 enacted", "FY2026 request", "FY2026 enacted", "Change"], rows, (1, 2, 3, 4),
        foot=["Total, after cancellations", f"{tt[0]:,.0f}", f"{tt[1]:,.0f}", f"{tt[2]:,.0f}", f"{tt[2] / tt[0] - 1:+.1%}".replace("-", "−")],
        tid="table-1")
    t["table-accounts"] = table(
        "Table 2. The ten accounts with the most aid committed, fiscal year 2024 (US$ million, adjusted for inflation to 2025 dollars).",
        ["Account", "Money given to", "Aid committed", "Share of all aid committed"],
        [[a, ag, n0(v), f'{v / D["obl"]["2024"][1]:.1%}'] for ag, a, v in D["accounts24"]], (2, 3), tid="table-2")
    rows = []
    for e in D["eras"]:
        top = "; ".join(f"{n} ({v / 1000:,.1f})" for n, v in e["top"])
        rows.append([f'{e["label"]}<br><span class="sub">{e["name"]}</span>', money(e["total"], 0), top, f'{e["top"][0][1] / e["total"]:.0%}'])
    t["table-eras"] = table(
        "Table 3. The five countries that received the most in each period (aid committed, US$ billion, adjusted for inflation to 2025 dollars).",
        ["Period", "Total", "Five largest recipients", "Largest’s share"], rows, (1, 3), tid="table-3")
    rows = [[n, money(a, 2), money(f, 2) if f >= 1000 else f"${f:,.0f} m"] for n, a, f in D["overlap"]]
    t["table-overlap"] = table(
        "Table 4. Aid and investment in eight of the largest aid recipients of fiscal year 2025.",
        ["Country", "Aid committed, FY2025", "Owned by US companies there, end of 2025"], rows, (1, 2), tid="table-4")
    return t


# ---------------------------------------------------------------------------------------------------
# Body: citations, charts, tables, contents
# ---------------------------------------------------------------------------------------------------
def build_body():
    body = (ROOT / "content" / "body.html").read_text(encoding="utf-8")
    ct, nt = chart_tables(), named_tables()

    def sub_chart_table(m):
        key = m.group(1)
        if key not in ct:
            raise SystemExit(f"no data table for chart {key}")
        return ct[key]
    body = re.sub(r"\{\{data:([a-z0-9-]+)\}\}", sub_chart_table, body)

    def sub_table(m):
        key = m.group(1)
        if key not in nt:
            raise SystemExit(f"no table named {key}")
        return nt[key]
    body = re.sub(r"\{\{table:([a-z0-9-]+)\}\}", sub_table, body)

    order = []

    def cite(m):
        refs = []
        for key in m.group(1).split(","):
            key = key.strip()
            if key not in SOURCES:
                raise SystemExit(f"cited but not in sources.json: {key}")
            if key not in order:
                order.append(key)
            n = order.index(key) + 1
            refs.append(f'<a href="#fn{n}" class="footnote-ref" role="doc-noteref" aria-label="Source {n}"><sup>{n}</sup></a>')
        return "".join(refs)
    body = re.sub(r"\{\{cite:([a-z0-9,\- ]+)\}\}", cite, body)

    unused = [k for k in SOURCES if k not in order]
    if unused:
        raise SystemExit(f"in sources.json but never cited: {unused}")

    tiers = {"data": "Official data", "law": "Official document", "research": "Research service", "press": "News and releases"}
    notes = ['<section id="sources" class="level2 unnumbered footnotes" role="doc-endnotes">',
             '<h2 data-id="sources" unnumbered>Sources</h2>',
             '<p>Numbered in the order they are first cited. The data files were queried directly, and every document was consulted at the address shown on December 11, 2026. Congressional Research Service reports were read in the public copies linked here.</p>',
             '<ol class="source-list">']
    for i, key in enumerate(order, 1):
        s = SOURCES[key]
        notes.append(f'<li id="fn{i}"><p>{s["text"]} <a href="{esc(s["url"])}">{esc(s["url"])}</a>'
                     f' <span class="tier">{tiers[s["tier"]]}</span></p></li>')
    notes.append("</ol></section>")
    body = body.replace("{{sources}}", "\n".join(notes))
    body = body.replace("{{source_count}}", str(len(order)))

    # Contents, from the h2 and h3 headings of numbered and unnumbered sections
    toc, sec, subsec, open_sub = ["<ul>"], 0, 0, False

    def heading(m):
        nonlocal sec, subsec, open_sub
        level, attrs, text = m.group(1), m.group(2), m.group(3)
        sid = re.search(r'data-id="([^"]+)"', attrs).group(1)
        unnumbered = "unnumbered" in attrs
        if level == "2":
            if open_sub:
                toc.append("</ul>")
                open_sub = False
            if sec or len(toc) > 1:
                toc.append("</li>")
            if unnumbered:
                toc.append(f'<li><a href="#{sid}" id="toc-{sid}">{text}</a>')
                return f'<h2 class="unnumbered">{text}</h2>'
            sec += 1
            subsec = 0
            toc.append(f'<li><a href="#{sid}" id="toc-{sid}"><span class="toc-section-number">{sec}</span> {text}</a>')
            return f'<h2 data-number="{sec}"><span class="header-section-number">{sec}</span> {text}</h2>'
        subsec += 1
        if not open_sub:
            toc.append("<ul>")
            open_sub = True
        toc.append(f'<li><a href="#{sid}" id="toc-{sid}"><span class="toc-section-number">{sec}.{subsec}</span> {text}</a></li>')
        return f'<h3 id="{sid}" data-number="{sec}.{subsec}"><span class="header-section-number">{sec}.{subsec}</span> {text}</h3>'
    body = re.sub(r"<h([23])((?: [a-z-]+=\"[^\"]*\"| unnumbered)*)>(.*?)</h\1>", heading, body)
    if open_sub:
        toc.append("</ul>")
    toc.append("</li></ul>")
    ids = set(re.findall(r'\bid="([^"]+)"', body))
    dead = sorted({h for h in re.findall(r'href="#([^"]+)"', body + "\n".join(toc)) if h not in ids})
    if dead:
        raise SystemExit(f"links to places that do not exist: {dead}")
    left = re.findall(r"\{\{[^}]+\}\}", body)
    if left:
        raise SystemExit(f"unfilled markers: {left}")
    return body, "\n".join(toc), len(order)


# ---------------------------------------------------------------------------------------------------
# Numbers quoted in the text, recomputed from the data. The build stops if the text and data disagree.
# ---------------------------------------------------------------------------------------------------
def text_checks(body):
    text = html.unescape(re.sub(r"<[^>]+>", " ", body))
    text = re.sub(r"\s+", " ", text)
    o = {int(k): v for k, v in D["obl"].items()}
    c = {int(k): v for k, v in D["cat"].items()}
    a = {int(k): v for k, v in D["ag"].items()}
    dis = {int(k): v for k, v in D["dis"].items()}
    tot = D["usdia_total"]
    hosts = D["usdia_hosts"]
    reg = dict(D["usdia_regions"])
    eras = {e["label"]: e for e in D["eras"]}
    b = lambda v: f"${v / 1000:,.1f} billion"
    drop = min(range(1947, 2026), key=lambda y: o[y][1] / o[y - 1][1])
    three = sum(r[1] - r[2] for r in D["recent"][:2]) + (D["recent_other"][2][1] - D["recent_other"][2][2])
    facts = [
        ("1949 peak", b(o[1949][1]) + " in 1949"),
        ("1997 low", b(o[1997][1]) + " in 1997"),
        ("2023 high", b(o[2023][1]) + " in 2023"),
        ("2025 total", b(o[2025][1]) + " in 2025"),
        ("2025 fall", f"{1 - o[2025][1] / o[2024][1]:.0%}".replace("%", " percent") + " below 2024"),
        ("2025 fall in dollars", b(o[2024][1] - o[2025][1]) + ", or 45 percent"),
        ("steepest since", "since 1948" if drop == 1948 and sorted(range(1947, 2026), key=lambda y: o[y][1] / o[y - 1][1])[1] == 2025 else None),
        ("lowest since 2002", "lowest since 2002" if max(y for y in range(1946, 2025) if o[y][1] < o[2025][1]) == 2002 else None),
        ("three countries", b(three) + " of it"),
        ("disbursements", f"{1 - dis[2025][1] / dis[2024][1]:.0%}".replace("%", " percent")),
        ("cumulative", f"${sum(v[1] for v in o.values()) / 1e6:.1f} trillion"),
        ("trend", f"about ${trend_line()['slope'] / 1000:.2f} billion a year, from ${trend_line()['fit'][0] / 1000:.0f} billion in 1946 to ${trend_line()['fit'][-1] / 1000:.0f} billion in 2025"),
        ("trend fit", f"only {trend_line()['r2']:.0%}".replace("%", " percent of the year-to-year variation")),
        ("reconstruction average", f"${eras['1946–1952']['total'] / 7 / 1000:.0f} billion a year"),
        ("security 2024", f"{c[2024][0] / sum(c[2024]):.0%}".replace("%", " percent of the total")),
        ("security peak", b(c[2023][0]) + " in 2023"),
        ("humanitarian cut", f"falling {1 - c[2025][6] / c[2024][6]:.0%}".replace("%", " percent")),
        ("democracy cut", f"a fall of {1 - c[2025][1] / c[2024][1]:.0%}".replace("%", " percent")),
        ("health 2021", b(c[2021][2]) + " in 2021"),
        ("economic 2023", b(c[2022][4]) + " and then " + b(c[2023][4])),
        ("accounts", f"{sum(x[2] for x in D['accounts24']) / o[2024][1]:.0%}".replace("%", " percent of the aid committed in fiscal year 2024")),
        ("USAID share", f"{sum(a[y][0] for y in range(2001, 2025)) / sum(a[y][8] for y in range(2001, 2025)):.0%}".replace("%", " percent of all aid committed")),
        ("USAID 2024", b(a[2024][0]) + " in 2024 alone"),
        ("State 2024", f"{a[2024][2] / a[2024][8]:.0%}".replace("%", " percent in 2024")),
        ("Defense 2024", f"the Defense Department {(a[2024][1] + a[2024][7]) / a[2024][8]:.0%}".replace("%", " percent")),
        ("USAID 2025", b(a[2025][0]) + " of commitments"),
        ("Ukraine 2025", f"{D['recent'][0][2] / o[2025][1]:.0%}".replace("%", " percent of the total")),
        ("Ukraine period", f"{eras['2022–2025']['top'][0][1] / eras['2022–2025']['total']:.0%}".replace("%", " percent of all aid committed from 2022")),
        ("Europe reconstruction", f"{eras['1946–1952']['reg']['Europe and Eurasia'] / eras['1946–1952']['total']:.0%}".replace("%", " percent of aid committed during reconstruction")),
        ("Europe now", f"at {eras['2022–2025']['reg']['Europe and Eurasia'] / eras['2022–2025']['total']:.0%}".replace("%", " percent")),
        ("countries", f"{D['countries_with_obligations']['2025']} countries and territories, down from {D['countries_with_obligations']['2024']}"),
        ("position", f"${tot / 1e6:.2f} trillion"),
        ("top five hosts", f"hold {sum(v for _, v in hosts[:5]) / tot:.0%}".replace("%", " percent of the total")),
        ("top ten hosts", f"ten largest hosts hold {sum(v for _, v in hosts[:10]) / tot:.0%}".replace("%", " percent")),
        ("Africa", f"Africa {reg['Africa'] / tot:.1%}".replace("%", " percent") + f", or ${reg['Africa'] / 1000:.1f} billion"),
        ("Europe share", f"Europe has {reg['Europe'] / tot:.1%}".replace("%", " percent")),
        ("holding companies", f"{D['usdia_industry'][0][1] / tot:.1%}".replace("%", " percent of the total")),
        ("flows 2025", f"${D['fdi_out']['2025']:.1f} billion, eight times" if 7.5 <= D["fdi_out"]["2025"] * 1000 / o[2025][0] < 8.5 else None),
        ("ten-year flows", f"${sum(D['fdi_out'][str(y)] for y in range(2016, 2026)) / 10:.0f} billion a year abroad, and foreign companies ${sum(D['fdi_in'][str(y)] for y in range(2016, 2026)) / 10:.0f} billion"),
        ("ceiling share", f"{205000 / tot:.1%}".replace("%", " percent of everything US companies own abroad")),
        ("request multiple", "almost six times" if 5.5 < D["titles_total"][2] / D["titles_total"][1] < 6 else None),
        ("enacted change", f"{1 - D['titles_total'][2] / D['titles_total'][0]:.1%}".replace("%", " percent below the year before")),
    ]
    bad = [name for name, s in facts if s is None or s not in text]
    if bad:
        for name, s in facts:
            if name in bad:
                print("  text does not say:", name, "->", s)
        raise SystemExit(f"{len(bad)} figure(s) in the text do not match the data")
    return len(facts)


def reading_time(body):
    prose = body.split('<section id="sources"')[0]
    for pat in (r"<details.*?</details>", r"<table.*?</table>"):
        prose = re.sub(pat, " ", prose, flags=re.S)
    words = len(re.sub(r"<[^>]+>", " ", prose).split())
    return max(1, round(words / 230))


def main():
    body, toc, count = build_body()
    checked = text_checks(body)
    css = (ROOT / "site" / "base.css").read_text(encoding="utf-8") + (ROOT / "site" / "extra.css").read_text(encoding="utf-8")
    css = css.replace("/* Technology Policy as Statecraft: site styles.", "/* Aid and Investment as Statecraft: site styles.")
    js_site = (ROOT / "site" / "site.js").read_text(encoding="utf-8")
    js_charts = (ROOT / "site" / "charts.js").read_text(encoding="utf-8")
    version = hashlib.sha256((css + js_site + js_charts).encode()).hexdigest()[:10]

    chart_data = {k: D[k] for k in ("obl", "cat", "ag", "eras", "recent", "fdi_out", "fdi_in", "usdia_total", "usdia_hosts", "usdia_industry")}
    page = (ROOT / "site" / "template.html").read_text(encoding="utf-8")
    fill = dict(META, body=body, toc=toc, asset_version=version, source_count=count,
                reading_time=reading_time(body),
                fa_2025=money(D["obl"]["2025"][1]), usdia=f'${D["usdia_total"] / 1e6:,.2f} tn',
                chart_data=json.dumps(chart_data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    for k, v in fill.items():
        page = page.replace("$" + k + "$", str(v))
    left = re.findall(r"\$[a-z_]+\$", page)
    if left:
        raise SystemExit(f"unfilled template fields: {sorted(set(left))}")

    if DOCS.exists():
        shutil.rmtree(DOCS)
    (DOCS / "assets").mkdir(parents=True)
    (DOCS / "data").mkdir()
    (DOCS / "index.html").write_text(page, encoding="utf-8")
    (DOCS / "assets" / "style.css").write_text(css, encoding="utf-8")
    (DOCS / "assets" / "site.js").write_text(js_site, encoding="utf-8")
    (DOCS / "assets" / "charts.js").write_text(js_charts, encoding="utf-8")
    shutil.copy(ROOT / "data" / "data.json", DOCS / "data" / "data.json")
    card = ROOT / "site" / "card.png"
    if card.exists():
        shutil.copy(card, DOCS / "assets" / "card.png")
    print(f"wrote docs/  ({count} sources, {checked} figures in the text checked against the data, about {reading_time(body)} minutes to read)")


if __name__ == "__main__":
    main()
