"""Build the website from content/body.html, the data file and the site/ assets.

    python data/make_data.py     # writes data/data.json and checks that the numbers add up
    python build.py              # writes the site into the folder above this one

    python chip_brief.py         # only when the bills or the brief's text change: prints the chip policy brief

The built site is index.html, assets/, data/, the PDF of the brief and the PDF of the chip policy
brief, in the folder GitHub Pages serves (the parent of source/). The build:

- numbers the sections and fills in every cross-reference ({{ref:...}}) from those numbers;
- numbers the sources in the order they are first cited, and stops if the text cites a source that
  is not in content/sources.json or if a listed source is never cited;
- writes the table under each chart from the same numbers the chart draws;
- recomputes the figures quoted in the text from the data file and stops if they disagree;
- writes where each chip measure stands ({{status:...}}), the table of measures and the chain map of
  the chapter on Congress from the chip_bills block of the data file, so they cannot disagree;
- copies in the chip policy brief, and stops if it is older than the data or the text it is made from;
- stops if a link inside the page points to a place that does not exist.
"""
import hashlib
import html
import json
import re
import shutil
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT.parent
D = json.loads((ROOT / "data" / "data.json").read_text(encoding="utf-8"))
SOURCES = json.loads((ROOT / "content" / "sources.json").read_text(encoding="utf-8"))
PDF = "Techno_Economic_Diffusion_Brief.pdf"
CHIP_BRIEF_PDF = "Chip_Policy_in_Congress_December_2026.pdf"  # written by chip_brief.py
CHECKED_ON = "December 23, 2026"

META = dict(
    brand="Techno Economic Diffusion",
    title="Techno Economic Diffusion",
    shorttitle="A Research Guide to Kennedy, Ding and How Technology Becomes National Power",
    subtitle="A research guide to how technology spreads through an economy and turns into national power. It explains the ideas of Paul Kennedy and Jeffrey Ding, reads two companion papers through them, and gives you questions, measures and sources for your own work.",
    status="Research guide",
    preparedfor="Prepared for the Statecraft Simulations Group, Robert M. Gates Initiative in American Statecraft.<br>Made by Ben Petrihos, Founding Fellow and White Cell Lead.",
    description="A research guide to techno economic diffusion (T-ED): the ideas of Paul Kennedy and Jeffrey Ding, evidence from two companion papers on US and Chinese technology policy and on US aid and investment, and a toolkit of research questions, measures and sources.",
    card_alt="Techno Economic Diffusion: a research guide, with an illustration of a technology spreading through an economy.",
    page_url="https://blpetrihos-hub.github.io/techno-economic-diffusion/",
    pdf_file=PDF,
    chip_brief_file=CHIP_BRIEF_PDF,
    repo_url="https://github.com/blpetrihos-hub/blpetrihos-hub.github.io/tree/main/techno-economic-diffusion",
)

TIERS = {
    "brief": "Course brief",
    "book": "Book",
    "article": "Peer-reviewed article",
    "companion": "Companion paper",
    "data": "Official data and reports",
    "report": "Research report",
    "law": "Legislation and law",
    "news": "News and commentary",
}
VIA = {
    "tpna": "Cited as reported in <em>Technology Policy as Statecraft</em>; not opened again for this guide.",
    "fa": "Cited as reported in <em>Aid and Investment as Statecraft</em>; not opened again for this guide.",
}

NUM = ' class="num"'


def esc(s):
    return html.escape(str(s), quote=True)


def shown_url(url):
    """The address as a reader sees it, with a break after each slash, underscore or hyphen."""
    shown = re.sub(r"^https://", "", url).rstrip("/")
    parts = re.split(r"([/_-])", shown)
    out = []
    for part in parts:
        out.append(esc(part))
        if part in "/_-":
            out.append("<wbr>")
    return "".join(out)


def n0(v):
    return f"{v:,.0f}"


def pct(part, whole, d=1):
    return f"{part / whole * 100:.{d}f}%"


# ---------------------------------------------------------------------------------------------------
# Chip measures before Congress: dates and the wording of where each measure stands
# ---------------------------------------------------------------------------------------------------
CB = D["chip_bills"]
BILLS = {m["id"]: m for m in CB["measures"]}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December")


def long_date(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{MONTHS[m - 1]} {d}, {y}"


def day(iso):
    """A date without its year: December 21."""
    return long_date(iso).rsplit(",", 1)[0]


def bill_status(m, short=False):
    """Where a measure stands, from its steps and outcome in the data file."""
    n, out = len(m["steps"]), m.get("outcome")
    if out:
        kind, when = out["kind"], long_date(out["date"])
        if kind == "signed":
            return "Signed into law" if short else f'Signed {when}; Public Law {out["public_law"]}'
        if kind == "unsigned":
            return "Law without signature" if short else f'Became law without the President’s signature, {when}; Public Law {out["public_law"]}'
        if kind == "vetoed":
            return "Vetoed" if short else f"Vetoed {when}"
        raise SystemExit(f'unknown outcome for {m["number"]}: {kind}')
    if n == 4:
        return "Sent to the President" if short else f'Sent to the President {long_date(m["steps"][3])}; no signature on record as of {long_date(CB["as_of"])}'
    if n in (2, 3):
        step = CB["stages"][n - 1]
        return step if short else f'{step}, {long_date(m["steps"][n - 1])}'
    return "In committee" if short else f'Introduced {long_date(m["steps"][0])}; referred to the {m["where"]}; no action since'


# ---------------------------------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------------------------------
def table(caption, head, rows, num_cols=(), foot=None, tid=None, plain_first=False, label=None):
    """A captioned table in the site's table style. `num_cols` are right-aligned."""
    out = []
    if tid:
        out.append(f'<div id="{tid}" class="table-wrap" role="region" tabindex="0" aria-label="{esc(label or re.sub("<[^>]+>", "", caption))}">')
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


def shown_fund(name):
    """Chart and table labels start with a capital. The data file keeps the source wording."""
    agency, fund = name.split(": ", 1)
    return f"{agency}: {fund[:1].upper()}{fund[1:]}"


def data_details(head, rows, num_cols, foot=None):
    return ('<details class="viz-data"><summary>Show the data</summary>'
            + table(None, head, rows, num_cols, foot=foot, plain_first=True) + "</details>")


def chart_tables():
    t = {}
    rd = D["rd_shares"]
    t["rd-shares"] = data_details(
        ["Economy"] + [f"{y}, % of world total" for y in rd["years"]],
        [[name] + [f"{v:.1f}" for v in vals] for name, vals in rd["series"]], (1, 2, 3))
    ch = D["chips"]
    t["chips"] = data_details(
        ["Fund", "US$ billion", "Share of total"],
        [[shown_fund(name), f"{v:.1f}", pct(v, ch["total"])] for name, v in ch["funds"]], (1, 2),
        foot=["Total", f'{ch["total"]:.1f}', "100.0%"])
    t["refining"] = data_details(
        ["Mineral and stage", "China’s share of the world total"],
        [[name, label] for name, _, label in D["refining"]["items"]], (1,))
    inv = D["investment"]
    t["investment-regions"] = data_details(
        ["Region", "US$ million", "Share of total"],
        [[name, n0(v), pct(v, inv["total"])] for name, v in inv["regions"]], (1, 2),
        foot=["All regions", n0(inv["total"]), "100.0%"])
    aid = D["aid"]["years"]
    t["aid"] = data_details(
        ["Fiscal year", "Not adjusted for inflation, US$ million", "Adjusted for inflation (2025 dollars), US$ million"],
        [[y, n0(aid[y][0]), n0(aid[y][1])] for y in sorted(aid)], (1, 2))
    t["chip-stages"] = data_details(
        ["Measure", "Sponsor", "Introduced", "Furthest step reached", "Where it stands"],
        [[f'{m["number"]}, {m["name"]}', m["sponsor"], long_date(m["steps"][0]),
          f'{len(m["steps"])} of {len(CB["stages"])}: {CB["stages"][len(m["steps"]) - 1]}', bill_status(m)]
         for m in CB["measures"]], ())
    # The calendar's key is its data: one numbered line for each marker on the strip.
    ahead = ' class="ahead"'
    t["chip-calendar"] = '<ol class="viz-notes viz-dates">' + "".join(
        f'<li{ahead if when > CB["as_of"] else ""}><span><b>{day(when)}.</b> {what}</span></li>'
        for when, what, _ in CB["calendar"]["events"]) + "</ol>"
    return t


def chain_items(column):
    """The measures that act on one step of the chain, for Figure 9."""
    items = []
    for m in CB["measures"]:
        if m["chain"] != column:
            continue
        cls = " ".join(c for c in ("by-congress" if m["group"] == "build" else "",
                                   "reached" if len(m["steps"]) >= 4 else "") if c)
        attr = f' class="{cls}"' if cls else ""
        items.append(f'<li{attr}><b>{m["number"]}</b>'
                     f'<span>{m["gloss"]}</span><em>{bill_status(m, short=True)}</em></li>')
    if not items:
        raise SystemExit(f"no chip measure acts on {column}")
    return "\n      ".join(items)


def tag(kind, text):
    return f'<span class="tag tag-{kind}">{text}</span>'


def named_tables():
    t = {}
    t["table-views"] = table(
        "Table 1. Two views of how technology shifts the balance among great powers. Source: the brief.{{cite:brief}}",
        ["Compared on", "Leading sector view", "Ding’s diffusion view"],
        [
            ["What wins", "Dominate a few hot new industries", "Spread foundational technologies across many industries"],
            ["When advantage shows", "Early, right after breakthroughs", "Late, after years of broad adoption"],
            ["Key asset", "Frontier research and star innovators", "Engineering skills, training systems and adoption capacity"],
            ["Policy instinct", "Win the invention race and protect crown jewels", "Win the diffusion marathon and build the workforce that can use the technology"],
        ], tid="table-1", label="Table 1. Two views of how technology shifts the balance among great powers.")

    inv, dif, stay = tag("inv", "Invention"), tag("dif", "Diffusion"), tag("stay", "Staying power")
    t["table-scoreboards"] = table(
        "Table 2. The same rivalry on two scoreboards. The entries for the United States and China are the judgments of <em>Technology Policy as Statecraft</em>, Table 4, quoted. The last column is this guide’s.{{cite:tpna}}",
        ["What is scored", "United States", "China", "End of the chain"],
        [
            ["Frontier technology", "Leads in the most complex systems: chip design, tools, advanced AI chips, cloud",
             "Closing in many fields; held back at the leading edge by export controls and complexity", inv],
            ["Research scale", "29.0 percent of world research spending in 2024, down from 38.9 in 2000; federal chip research awards canceled",
             "29.6 percent in 2024, up from 4.8 in 2000", inv],
            ["Manufacturing and processing", "Rebuilding leading-edge chip capacity with subsidies; schedules slipping; shortage of skilled workers",
             "Dominant in mineral refining and in mid-range manufacturing", dif],
            ["Installed base in the Global South", "Subsea cables, cloud and data centers through private firms",
             "Telecom networks, devices, growing platform and data center presence", dif],
            ["Consistency over time", "Method changes with each administration; several programs have ended or lapsed",
             "Long-running plans and scheduled forums", stay],
        ], tid="table-2", label="Table 2. The same rivalry on two scoreboards.")

    com = tag("stay", "Commitments")
    across = tag("dif", "Across borders")

    def m(name, which):
        return f'{name}<span class="sub">{which}</span>'
    chain_tag = {"invention": inv, "diffusion": dif, None: tag("stay", "Outside the chain")}
    acts = {"restrict": "Restricts", "build": "Builds", "other": "Taxes and credits"}
    t["table-bills"] = table(
        f'Table 3. Chip measures before the {CB["congress"]}th Congress in December 2026, as of {long_date(CB["as_of"])}. '
        "What each would do is summarized from its text. The last column is this guide’s reading.",
        ["Measure", "What it would do", "Where it stands", "What it acts on"],
        [[m(f'{b["number"]}{{{{cite:{b["id"]}}}}}', b["name"]), b["does"], bill_status(b),
          m(acts[b["group"]], chain_tag[b["chain"]])] for b in CB["measures"]],
        tid="table-3", label="Table 3. Chip measures before Congress in December 2026.")

    t["table-measures"] = table(
        "Table 4. What to measure, which end of the chain it describes (the label under each measure), and where to start looking.",
        ["Measure", "What it tells you, and what it misses", "Where to start"],
        [
            [m("Share of world research and development spending", inv),
             "Effort at the front of the chain. Says nothing about use.",
             "National Science Board, <em>Science and Engineering Indicators</em>{{cite:nsb}}"],
            [m("Patents and scientific papers", inv),
             "The innovation scoreboards Ding warns about. Useful beside adoption measures, never instead of them.",
             "The National Science Board’s indicators are the usual starting point{{cite:nsb}}"],
            [m("Plants funded, built and opened on schedule", dif),
             "Whether capability is being installed. Delays point to skills and suppliers.",
             "Congressional Research Service and Government Accountability Office reports on the CHIPS Act{{cite:crs-fabs,gao-rd}}"],
            [m("Trained workforce: engineers and technicians, and jobs left unfilled", dif),
             "The constraint Ding ranks first. Hard to compare across countries.",
             "For chips, the Congressional Research Service report on funded plants.{{cite:crs-fabs}} Beyond chips, national education and labor statistics, which the companion papers do not use"],
            [m("Share of world refining, processing or manufacturing", dif),
             "Where capability exists at scale. Not how it was built or how productive it is.",
             "International Energy Agency, <em>Global Critical Minerals Outlook</em>{{cite:iea}}"],
            [m("Use of the technology by firms and sectors", dif),
             "The measure the theory asks for, and the one least often published. The first companion paper found little reliable data on the adoption of artificial intelligence in Africa or Latin America.",
             "A gap. Finding or building this measure is a contribution in itself{{cite:tpna}}"],
            [m("Foreign direct investment: yearly amounts, new-build projects by sector, and who receives them", across),
             "Where firms are carrying technology. Not whether it spreads once it arrives.",
             "UNCTAD, <em>World Investment Report</em>;{{cite:unctad}} World Bank, World Development Indicators{{cite:wb}}"],
            [m("Where a country’s companies hold capital abroad", across),
             "The long-run pattern of presence. Distorted by holding companies and financial centers.",
             "Bureau of Economic Analysis, for US companies{{cite:bea}}"],
            [m("Official finance to partner countries: aid and loans", com),
             "What a government can direct. Money committed is not money paid out, and categories differ between donors.",
             "ForeignAssistance.gov for the United States;{{cite:fagov}} AidData for China{{cite:aiddata}}"],
            [m("Commitments against the base: defense spending, debt and investment as shares of the economy", com),
             "Kennedy’s test of overstretch. Not in either companion paper.",
             'Not used in the companion papers. Standard public sources are the <a href="https://www.sipri.org/databases/milex">SIPRI Military Expenditure Database</a>, the World Bank’s <a href="https://databank.worldbank.org/source/world-development-indicators">World Development Indicators</a> and the IMF’s <a href="https://www.imf.org/en/Publications/WEO">World Economic Outlook</a> database'],
        ], tid="table-4")
    return t


# ---------------------------------------------------------------------------------------------------
# Body: tables, section numbers, cross-references, citations, contents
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

    # The chapter on Congress: the date the bills were read, where each one stands, and the chain map
    def sub_status(m):
        if m.group(1) not in BILLS:
            raise SystemExit(f"no chip measure called {m.group(1)}")
        return bill_status(BILLS[m.group(1)])
    body = re.sub(r"\{\{status:([a-z0-9]+)\}\}", sub_status, body)
    body = re.sub(r"\{\{chain:([a-z]+)\}\}", lambda m: chain_items(m.group(1)), body)
    body = re.sub(r"\{\{where:([a-z0-9]+)\}\}", lambda m: bill_status(BILLS[m.group(1)], short=True), body)
    body = body.replace("{{asof}}", long_date(CB["as_of"]))
    if "{{chipbrief" in body:
        made = check_chip_brief()[1]
        body = body.replace("{{chipbrief}}", CHIP_BRIEF_PDF).replace("{{chipbrief_pages}}", str(made["pages"]))

    # Sources, numbered in the order they are first cited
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

    notes = ['<section id="sources" class="level2 unnumbered footnotes" role="doc-endnotes">',
             '<h2 data-id="sources" unnumbered>Sources</h2>',
             '<p>Numbered in the order they are first cited. Each number in the guide leads to the entry below.</p>',
             f'<p>Unless a note says otherwise, the brief, the two companion papers, the books and the journal articles were confirmed with the DOI registry, the publisher or a library record on {CHECKED_ON}. A source marked as cited as reported in a companion paper was checked by that paper, and this guide did not open it again.</p>',
             f'<p>The bills in {{{{ref:congress}}}} are the exception. Each was read on Congress.gov on {long_date(CB["as_of"])}: the text, and the record of actions for where it stands. The one news report and the one law firm summary are named as such, and the guide uses them only for what the official record does not carry.</p>',
             '<figure class="side-art">',
             '<img src="assets/img/side-sources.jpg" width="720" height="960" alt="Illustration: a closed ledger, a box of blank cards, a pen and a lamp, with a path leading back to a factory, a farm and a clinic." loading="lazy" decoding="async">',
             '<figcaption>Illustration. Each claim leads back to a checked source.</figcaption>',
             '</figure>',
             '<ol class="source-list">']
    for i, key in enumerate(order, 1):
        s = SOURCES[key]
        via = f' {VIA[s["via"]]}' if s.get("via") else ""
        notes.append(
            f'<li id="fn{i}"><p class="source-cite">{s["text"]}{via}</p>'
            f'<p class="source-where"><a href="{esc(s["url"])}">{shown_url(s["url"])}</a></p>'
            f'<p class="source-kind"><span class="tier">{TIERS[s["tier"]]}</span></p></li>'
        )
    notes.append("</ol></section>")
    body = body.replace("{{sources}}", "\n".join(notes))

    # Contents and section numbers, from the h2 and h3 headings
    toc, sec, subsec, open_sub = ["<ul>"], 0, 0, False
    where = {}

    def heading(m):
        nonlocal sec, subsec, open_sub
        level, attrs, text = m.group(1), m.group(2), m.group(3)
        sid = re.search(r'data-id="([^"]+)"', attrs).group(1)
        unnumbered = "unnumbered" in attrs
        if sid in where:
            raise SystemExit(f"two headings share the id {sid}")
        if level == "2":
            if open_sub:
                toc.append("</ul>")
                open_sub = False
            if sec or len(toc) > 1:
                toc.append("</li>")
            if unnumbered:
                where[sid] = f"“{text}”"
                toc.append(f'<li><a href="#{sid}" id="toc-{sid}">{text}</a>')
                return f'<h2 class="unnumbered">{text}</h2>'
            sec += 1
            subsec = 0
            where[sid] = f"section {sec}"
            toc.append(f'<li><a href="#{sid}" id="toc-{sid}"><span class="toc-section-number">{sec}</span> {text}</a>')
            return f'<h2 data-number="{sec}"><span class="header-section-number">{sec}</span> {text}</h2>'
        subsec += 1
        if not open_sub:
            toc.append("<ul>")
            open_sub = True
        where[sid] = f"section {sec}.{subsec}"
        toc.append(f'<li><a href="#{sid}" id="toc-{sid}"><span class="toc-section-number">{sec}.{subsec}</span> {text}</a></li>')
        return f'<h3 id="{sid}" data-number="{sec}.{subsec}"><span class="header-section-number">{sec}.{subsec}</span> {text}</h3>'
    body = re.sub(r"<h([23])((?: [a-z-]+=\"[^\"]*\"| unnumbered)*)>(.*?)</h\1>", heading, body)
    if open_sub:
        toc.append("</ul>")
    toc.append("</li></ul>")

    # Cross-references: {{ref:id}} becomes "section 7.3", {{Ref:id}} "Section 7.3", each a link
    def ref(m):
        cap, sid = m.group(1) == "Ref", m.group(2)
        if sid not in where:
            raise SystemExit(f"cross-reference to a heading that does not exist: {sid}")
        label = where[sid]
        if cap:
            label = label[0].upper() + label[1:]
        return f'<a href="#{sid}">{label}</a>'
    body = re.sub(r"\{\{(ref|Ref):([a-z0-9-]+)\}\}", ref, body)

    ids = re.findall(r'\bid="([^"]+)"', body)
    twice = sorted({i for i in ids if ids.count(i) > 1})
    if twice:
        raise SystemExit(f"ids used more than once: {twice}")
    dead = sorted({h for h in re.findall(r'href="#([^"]+)"', body + "\n".join(toc)) if h not in set(ids)})
    if dead:
        raise SystemExit(f"links to places that do not exist: {dead}")
    left = re.findall(r"\{\{[^}]+\}\}", body)
    if left:
        raise SystemExit(f"unfilled markers: {left}")

    # Figures and tables are numbered by hand in the text; make sure the numbers run in order.
    figs = re.findall(r'<figure id="fig-(\d+)"', body)
    caps = re.findall(r"<figcaption>Figure (\d+)\.", body)
    if figs != [str(i) for i in range(1, len(figs) + 1)] or caps != figs:
        raise SystemExit(f"figure numbers out of order: ids {figs}, captions {caps}")
    tabs = re.findall(r'<div id="table-(\d+)"', body)
    tcaps = re.findall(r"<caption>Table (\d+)\.", body)
    if tabs != [str(i) for i in range(1, len(tabs) + 1)] or tcaps != tabs:
        raise SystemExit(f"table numbers out of order: ids {tabs}, captions {tcaps}")

    # Mark sections that carry a margin illustration. The figure stays in the text,
    # after the opening paragraph, so smaller screens still meet it while reading.
    # On a wide screen the opening and the illustration share a lead, and the
    # figures and tables below it use the full width of the page.
    def top_blocks(html):
        """Split a fragment into its top-level pieces, keeping the whitespace before each."""
        blocks, i, n = [], 0, len(html)
        while i < n:
            start = i
            while i < n and html[i].isspace():
                i += 1
            if i >= n or html.startswith("</section>", i) or html[i] != "<":
                blocks.append(html[start:])
                break
            m = re.match(r"<([A-Za-z][\w:-]*)", html[i:])
            if not m:
                blocks.append(html[start:])
                break
            tag = m.group(1).lower()
            gt = html.find(">", i)
            if gt == -1:
                blocks.append(html[start:])
                break
            if html[gt - 1] == "/" or tag in {"img", "br", "hr", "input"}:
                i = gt + 1
                blocks.append(html[start:i])
                continue
            depth, pos = 1, gt + 1
            token = re.compile(r"<(/?)" + re.escape(tag) + r"\b", re.I)
            while depth and pos < n:
                mm = token.search(html, pos)
                if not mm:
                    pos = n
                    break
                end = html.find(">", mm.end())
                if end == -1:
                    pos = n
                    break
                if mm.group(1):
                    depth -= 1
                elif html[end - 1] != "/":
                    depth += 1
                pos = end + 1
            i = pos
            blocks.append(html[start:i])
        return blocks

    def lead_stops(block, taken):
        s = block.lstrip()
        if s.startswith(("</section>", "<figure", '<div id="table-', '<div class="qgroup"', '<div class="cards"', "<dl", '<ul class="reading"')):
            return True
        # A subsection heading stays with the text under it, unless the picture
        # would otherwise sit beside nothing but the heading.
        return s.startswith("<h3") and taken > 0

    def mark_side_art(m):
        section = m.group(0)
        if 'class="side-art"' not in section:
            return section
        section = section.replace('class="', 'class="has-side ', 1)
        lead = re.search(
            r'(<section\b[^>]*>)(.*?)(<figure class="side-art">.*?</figure>)',
            section,
            flags=re.S,
        )
        if not lead:
            return section
        rest = section[lead.end():]
        extra, taken = [], 0
        blocks = top_blocks(rest)
        sid = re.search(r'\bid="([^"]+)"', lead.group(1))
        # These sections are lists, not charts. Keeping the list in the lead lets
        # it start beside the picture instead of leaving a blank gap under a short opening.
        keep_list = bool(sid) and sid.group(1) in {"glossary", "reading", "limits", "sources"}
        for i, block in enumerate(blocks):
            nxt = blocks[i + 1].lstrip() if i + 1 < len(blocks) else ""
            if block.lstrip().startswith("</section>"):
                break
            # A reading-list heading stays with its list. The picture is taller
            # than the opening line, and a heading left beside it would sit
            # apart from the entries.
            if not keep_list and (lead_stops(block, taken) or (block.lstrip().startswith("<h3") and nxt.startswith('<ul class="reading"'))):
                break
            extra.append(block)
            if block.strip():
                taken += 1
        joined = "".join(extra)
        # The blocks after the picture stay in the lead, so on a wide screen the
        # opening runs beside the illustration instead of leaving a gap.
        return (
            lead.group(1)
            + '<div class="section-lead"><div class="section-lead-copy">'
            + lead.group(2)
            + "</div>"
            + lead.group(3)
            + '<div class="section-lead-more">'
            + joined.strip()
            + "</div></div>"
            + rest[len(joined):]
        )

    body = re.sub(r"<section\b[^>]*>.*?</section>", mark_side_art, body, flags=re.S)
    return body, "\n".join(toc), len(order), len(figs), len(tabs)


# ---------------------------------------------------------------------------------------------------
# Numbers quoted in the text, recomputed from the data. The build stops if the text and data disagree.
# ---------------------------------------------------------------------------------------------------
def bill_facts():
    """Sentences and figure titles of the chapter on Congress, written out from the chip_bills block.

    A bill that moves changes these, which stops the build until the text has been brought up to
    date. The chip policy brief shares some of the sentences, and chip_brief.py checks it against them.
    """
    usd = lambda v: f"${v:,}"
    ms = CB["measures"]
    s6, h6, cr = CB["s6088"], CB["hr6207"], CB["credit_48d"]
    s48, h11 = CB["s4810"], CB["hr11466"]
    reach = {m["id"]: len(m["steps"]) for m in ms}
    sent = [m for m in ms if reach[m["id"]] >= 4]
    waiting = [m for m in ms if reach[m["id"]] == 1]
    build = [m for m in ms if m["group"] == "build"]
    ahead = [e for e in CB["calendar"]["events"] if e[2] == "deadline"]
    last_four = [(date.fromisoformat(CB["congress_ends"]) - timedelta(days=k)).isoformat() for k in (3, 2, 1, 0)]
    sb = BILLS["s6088"]["steps"]
    hb = BILLS["hr6207"]["steps"]
    return [
        ("bills: how many moved", "Two passed both chambers and went to the President. Six stayed in committee."
            if len(ms) == 8 and len(sent) == 2 and len(waiting) == 6 and not any(m["outcome"] for m in ms) else None),
        ("bills: Figure 8 title", "Two of eight chip measures reached the President. Six did not leave committee"
            if len(ms) == 8 and len(sent) == 2 and len(waiting) == 6 else None),
        ("bills: Figure 9 title", "The two measures that moved restrict. The three that would add plants, skills or investment did not move"
            if len(sent) == 2 and all(m["group"] == "restrict" for m in sent) and len(build) == 3 and all(reach[m["id"]] == 1 for m in build) else None),
        ("bills: Figure 10 title", "Four deadlines fall on the last four days of the Congress"
            if [e[0] for e in ahead] == last_four else None),
        ("bills: as-of date in the status box", f'Where things stood on {long_date(CB["as_of"])}'),
        ("S. 6088 in the Senate", f"introduced in the Senate on {day(sb[0])} and passed the same day by unanimous consent" if sb[0] == sb[1] else None),
        ("S. 6088 in the House", f'passed it the next day, {s6["house_yeas"]} to {s6["house_nays"]}, and it went to the President that day'
            if sb[2] == sb[3] and date.fromisoformat(sb[2]) - date.fromisoformat(sb[1]) == timedelta(days=1) else None),
        ("S. 6088 in two days", "from introduction to the President in two days"
            if (date.fromisoformat(sb[3]) - date.fromisoformat(sb[0])).days + 1 == 2 else None),
        ("S. 6088 thresholds", f'a total processing performance of {s6["restricted_total_processing_performance"]:,} or more or a total DRAM bandwidth of {s6["restricted_dram_bandwidth_gb_per_second"]:,} gigabytes per second or more'),
        ("S. 6088 notice", f'At least {s6["notice_to_congress_days"]} days before it approves a license'),
        ("S. 6088 China share", f'no more than {s6["china_share_of_us_shipments_cap_pct"]} percent of those shipped to customers in the United States'),
        ("S. 6088 penalty", f'from {usd(s6["civil_penalty_from_usd"])} to {usd(s6["civil_penalty_to_usd"])}, or from {s6["civil_penalty_multiple_from"]} to {s6["civil_penalty_multiple_to"]} the value of the transaction'),
        ("S. 6088 enforcement", f'for {s6["limitation_years"]} years after a violation. Commerce is to station at least {s6["export_control_officers"]} export control officers at US posts abroad, and is given a target of {s6["license_decision_target_days"]} days'),
        ("S. 6088 clocks", f'{s6["remote_access_rule_days"]} days for the rule on remote access to chips, {s6["equipment_list_days"]} days for the list of chokepoint equipment, {s6["equipment_rule_days"]} days for the certification on allies, {s6["strategy_days"]} days for a strategy report, and one year for the chip security rule'
            if s6["chip_security_rule_years"] == 1 else None),
        ("S. 6088 statement", f'On {day(s6["president_statement"])} he told NBC News'),
        ("S. 6088 tenth day", f'For S. 6088, presented {day(s6["presented"])}, the tenth day is {long_date(s6["tenth_day"])}'),
        ("H.R. 6207 tenth day", f'For H.R. 6207, presented {day(h6["presented"])}, it is {day(h6["tenth_day"])}'),
        ("H.R. 6207 path", f"passed the House by voice vote on {long_date(hb[1])} and the Senate by unanimous consent on {day(hb[2])}, and went to the President on {day(hb[3])}"),
        ("H.R. 6207 term", f'for {h6["prohibition_years"]} years from the day the agreement is signed'),
        ("credit rate", f'from {cr["earlier_rate_pct"]} to {cr["rate_pct"]} percent of the investment'),
        ("credit end", f'construction begins after {long_date(cr["closes_to_construction_beginning_after"])}'),
        ("credit extension", f'change that one date to {long_date(cr["s5809_would_move_that_to"])}'),
        ("S. 4810 grants", f'up to ${s48["grant_cap_usd"] // 1000000} million each, for up to five years' if s48["grant_years"] == 5 else None),
        ("S. 4810 share", f'capped at {s48["federal_share_cap_pct"]} percent'),
        ("H.R. 11466", f'at {h11["tax_rate_2027_pct"]} percent in 2027, and use the money for a credit of up to ${h11["credit_cap_per_device_usd"]} per device'),
        ("end of the Congress", f'December 1, 2026 to {long_date(CB["congress_ends"])}'),
    ]


def text_checks(body):
    text = html.unescape(re.sub(r"<[^>]+>", " ", body))
    text = re.sub(r"\s+", " ", text)
    rd = {name: vals for name, vals in D["rd_shares"]["series"]}
    ch, funds = D["chips"], dict(D["chips"]["funds"])
    st = D["chips_status"]
    ref = {name: (v, label) for name, v, label in D["refining"]["items"]}
    inv = D["investment"]
    reg, ind = dict(inv["regions"]), dict(inv["industries"])
    aid = {int(k): v for k, v in D["aid"]["years"].items()}
    pur, ptot = dict(D["purpose_2024"]["items"]), D["purpose_2024"]["total"]
    sf, cf = D["strategic_fdi"], D["china_finance"]
    b = lambda v: f"${v / 1000:,.1f} billion"
    p0 = lambda a, c: f"{a / c:.0%}".replace("%", " percent")
    p1 = lambda a, c: f"{a / c:.1%}".replace("%", " percent")
    times = inv["invested_abroad_2025_bn"] * 1000 / aid[2025][0]
    facts = [
        ("research shares 2000", f'{rd["United States"][0]} percent of the world’s research and development spending and China for {rd["China"][0]} percent'),
        ("research shares 2024", f'{rd["United States"][2]:.1f} percent and {rd["China"][2]} percent'),
        ("China ahead in 2024", "passed the US share in 2024" if rd["China"][2] > rd["United States"][2] else None),
        ("CHIPS total", f'${ch["total"]} billion: ${funds["Commerce: manufacturing incentives"]:.1f} billion for manufacturing incentives, ${funds["Commerce: research and development"]:.1f} billion for research and development'),
        ("CHIPS workforce", f'${funds["National Science Foundation: workforce and education"]} billion, or {p1(funds["National Science Foundation: workforce and education"], ch["total"])} of the total'),
        ("CHIPS committed", f'${st["direct_funding_committed_bn"]} billion in direct funding to {st["projects"]} projects'),
        ("CHIPS jobs", f'{st["jobs_that_could_go_unfilled"]:,} new semiconductor jobs, {st["unfilled_share_of_new_jobs_pct"]} percent of those created'),
        ("CHIPS research", f'${st["research_awards_canceled_bn"]} billion of the ${st["research_appropriated_bn"]:.0f} billion appropriated'),
        ("refining", f'about {ref["Lithium refining"][0]} percent of the world’s lithium, {ref["Cobalt refining"][0]} percent of its cobalt, {ref["Magnet rare earth separation"][0]} percent of its magnet rare earths and more than {ref["Battery-grade graphite"][0]} percent of its battery-grade graphite'),
        ("refining floor", "70 percent or more of several critical minerals" if min(ref[k][0] for k in ("Lithium refining", "Cobalt refining", "Magnet rare earth separation", "Battery-grade graphite")) >= 70 else None),
        ("strategic sectors", f'barely 10 percent of the projects in those sectors, against more than 20 percent' if sf["ldc_lmic_share_of_strategic_sector_projects_pct"] == "barely 10" else None),
        ("investment total", f'${inv["total"] / 1e6:.2f} trillion'),
        ("investment Europe and Africa", f'Europe held {p1(reg["Europe"], inv["total"])} and Africa {p1(reg["Africa"], inv["total"])}'),
        ("investment summary", f'Of what US companies own abroad, {p1(reg["Europe"], inv["total"])} is in Europe and {p1(reg["Africa"], inv["total"])} is in Africa'),
        ("holding companies", f'{p1(ind["Holding companies (nonbank)"], inv["total"])}, is held through holding companies, and manufacturing is {p1(ind["Manufacturing"], inv["total"])}'),
        ("invested abroad 2025", f'${inv["invested_abroad_2025_bn"]} billion abroad, eight times the {b(aid[2025][0])} of aid' if 7.5 <= times < 8.5 else None),
        ("aid peaks", f"peaked at {b(aid[1949][1])} in 1949, sank to {b(aid[1997][1])} in 1997, climbed to {b(aid[2023][1])} in 2023 and fell to {b(aid[2025][1])} in 2025, {p0(aid[2024][1] - aid[2025][1], aid[2024][1])} below 2024"),
        ("aid high", "the highest in the series" if max(aid, key=lambda y: aid[y][1]) == 2023 else None),
        ("aid purposes", f'peace and security took {p0(pur["Peace and Security"], ptot)} of aid committed, humanitarian aid {p0(pur["Humanitarian Assistance"], ptot)}, health {p0(pur["Health"], ptot)} and economic development {p0(pur["Economic Development"], ptot)}'),
        ("education share", "Education and social services took under 2 percent" if pur["Education and Social Services"] / ptot < 0.02 else None),
        ("China finance", f'from {cf["share_to_low_and_lower_middle_income_2000_pct"]} percent in 2000 to {cf["share_to_low_and_lower_middle_income_2023_pct"]} percent in 2023'),
    ]
    facts += bill_facts()
    bad = [name for name, s in facts if s is None or s not in text]
    if bad:
        for name, s in facts:
            if name in bad:
                print("  text does not say:", name, "->", s)
        raise SystemExit(f"{len(bad)} figure(s) in the text do not match the data")
    return len(facts)


def chip_brief_fingerprint(cites):
    """A hash of everything the chip policy brief is made from: the chip_bills block, the brief's words,
    layout and script, its illustration and the sources it cites."""
    h = hashlib.sha256()
    h.update(json.dumps(CB, ensure_ascii=False, sort_keys=True).encode())
    for path in ("content/chip_brief.html", "site/chip_brief.css", "chip_brief.py", "site/img/side-congress.jpg"):
        h.update((ROOT / path).read_bytes())
    h.update(json.dumps([SOURCES.get(k) for k in cites], ensure_ascii=False, sort_keys=True).encode())
    return h.hexdigest()[:16]


def check_chip_brief():
    """The chip policy brief is printed by chip_brief.py, not by this build. Stop if it is missing or out of date."""
    pdf, stamp = ROOT / "content" / CHIP_BRIEF_PDF, ROOT / "content" / "chip_brief.json"
    again = "run: python chip_brief.py"
    if not pdf.exists() or not stamp.exists():
        raise SystemExit(f"the chip policy brief is missing: content/{CHIP_BRIEF_PDF}; {again}")
    made = json.loads(stamp.read_text(encoding="utf-8"))
    if made.get("fingerprint") != chip_brief_fingerprint(made.get("cites", [])):
        raise SystemExit(f"content/{CHIP_BRIEF_PDF} is older than the data or the text it is made from; {again}")
    return pdf, made


def reading_time(body):
    prose = body.split('<section id="sources"')[0]
    for pat in (r"<details.*?</details>", r"<table.*?</table>"):
        prose = re.sub(pat, " ", prose, flags=re.S)
    words = len(re.sub(r"<[^>]+>", " ", prose).split())
    return max(1, round(words / 230))


def main():
    body, toc, count, nfigs, ntabs = build_body()
    checked = text_checks(body)
    css = "".join((ROOT / "site" / f).read_text(encoding="utf-8") for f in ("base.css", "extra.css", "ted.css"))
    css = css.replace("/* Technology Policy as Statecraft: site styles.", "/* Techno Economic Diffusion: site styles.")
    js_site = (ROOT / "site" / "site.js").read_text(encoding="utf-8")
    js_charts = (ROOT / "site" / "charts.js").read_text(encoding="utf-8")
    version = hashlib.sha256((css + js_site + js_charts).encode()).hexdigest()[:10]

    chart_data = dict(
        rd_shares={k: D["rd_shares"][k] for k in ("years", "series")},
        chips={k: D["chips"][k] for k in ("total", "funds")},
        refining=D["refining"]["items"],
        investment={k: D["investment"][k] for k in ("total", "regions")},
        aid=D["aid"]["years"],
        chip_bills=dict(
            as_of=CB["as_of"], stages=CB["stages"], groups=CB["groups"], calendar=CB["calendar"],
            measures=[dict({k: m[k] for k in ("number", "name", "short", "sponsor", "steps", "group")},
                           status=bill_status(m)) for m in CB["measures"]],
        ),
    )
    chip_brief, chip_brief_made = check_chip_brief()
    page = (ROOT / "site" / "template.html").read_text(encoding="utf-8")
    fill = dict(META, body=body, toc=toc, asset_version=version, source_count=count,
                reading_time=reading_time(body), figure_count=nfigs, table_count=ntabs, chip_brief_pages=chip_brief_made["pages"],
                chart_data=json.dumps(chart_data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    for k, v in fill.items():
        page = page.replace("$" + k + "$", str(v))
    left = re.findall(r"\$[a-z_]+\$", page)
    if left:
        raise SystemExit(f"unfilled template fields: {sorted(set(left))}")

    pdf = ROOT / "content" / PDF
    if not pdf.exists():
        raise SystemExit(f"the brief is missing: content/{PDF}")

    (SITE / "assets").mkdir(exist_ok=True)
    (SITE / "data").mkdir(exist_ok=True)
    (SITE / "index.html").write_text(page, encoding="utf-8")
    (SITE / "assets" / "style.css").write_text(css, encoding="utf-8")
    (SITE / "assets" / "site.js").write_text(js_site, encoding="utf-8")
    (SITE / "assets" / "charts.js").write_text(js_charts, encoding="utf-8")
    shutil.copy(ROOT / "data" / "data.json", SITE / "data" / "data.json")
    shutil.copy(pdf, SITE / PDF)
    shutil.copy(chip_brief, SITE / CHIP_BRIEF_PDF)
    card = ROOT / "site" / "card.png"
    if card.exists():
        shutil.copy(card, SITE / "assets" / "card.png")
    img_src = ROOT / "site" / "img"
    img_dst = SITE / "assets" / "img"
    if img_dst.exists():
        shutil.rmtree(img_dst)
    if img_src.exists():
        shutil.copytree(img_src, img_dst)
    missing = [name for name in (
        "hero-diffusion.jpg", "emblem-ted.jpg", "favicon-ted.png", "apple-touch-ted.png",
        "side-brief.jpg", "side-use.jpg", "side-chain.jpg", "side-base.jpg",
        "side-skills.jpg", "side-borders.jpg", "side-research.jpg", "side-commitments.jpg", "side-together.jpg",
        "side-evidence.jpg", "side-congress.jpg", "side-terms.jpg", "side-reading.jpg", "side-limits.jpg", "side-sources.jpg",
    ) if not (img_dst / name).exists()]
    if missing:
        raise SystemExit(f"illustrations missing: {missing}")
    print(f"wrote the site to {SITE.name}/  ({count} sources, {nfigs} figures, {ntabs} tables, "
          f"{checked} figures in the text checked against the data, about {reading_time(body)} minutes to read)")


if __name__ == "__main__":
    main()
