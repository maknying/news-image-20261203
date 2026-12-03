#!/usr/bin/env python3
"""The World in One Page, 3 December 2026.

Renders a 1024x1024 newspaper front page summing up 3 December 2026 in
exactly 45 verified stories. Pure Python standard library + Pillow, no
network at render time, no timestamps, no randomness: the same fonts and
the same layout code always produce byte-identical output.

Fonts are DejaVu (serif for the masthead and lead headline, sans for the
rest), loaded from the system font directories with a graceful fallback
to Pillow's built-in bitmap font if DejaVu is missing.

Usage: python3 main.py
Writes entry.png to $MAKEFUN_OUTPUT_DIR, or ./out/entry.png when unset.
"""

import hashlib
import os
import sys

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Page geometry and palette
# ---------------------------------------------------------------------------

PAGE_W = 1024
PAGE_H = 1024
MARGIN = 24                      # content inset from the page edge
CONTENT_W = PAGE_W - 2 * MARGIN  # 976
COLUMNS = 4
GUTTER = 12
FOOTER_Y = 988
COLUMN_FLOOR = 976               # stories must end above this line

PAPER = (247, 243, 232)   # warm newsprint
INK = (17, 17, 17)        # near-black
RED = (172, 32, 32)       # section headers / kicker
GOLD = (201, 162, 52)     # "by the numbers" label
GREY = (105, 100, 90)     # footer
BAR = (15, 15, 15)        # numbers strip background
RULE = (17, 17, 17)

# ---------------------------------------------------------------------------
# Font loading. DejaVu ships with most Linux installs; if it is absent we
# fall back to Pillow's built-in bitmap font so the script still renders.
# ---------------------------------------------------------------------------

_SERIF_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
]
_SANS_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
_SANS_BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def _load_font(candidates, size):
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default(size)


class Fonts:
    """All typefaces used on the page, created once."""

    def __init__(self):
        self.masthead = _load_font(_SERIF_CANDIDATES, 56)
        self.dateline = _load_font(_SANS_BOLD_CANDIDATES, 11)
        self.kicker = _load_font(_SANS_BOLD_CANDIDATES, 10)
        self.lead_head = _load_font(_SERIF_CANDIDATES, 30)
        self.lead_body = _load_font(_SANS_CANDIDATES, 15)
        self.strip_label = _load_font(_SANS_BOLD_CANDIDATES, 11)
        self.strip_item = _load_font(_SANS_CANDIDATES, 11)
        self.section = _load_font(_SANS_BOLD_CANDIDATES, 11)
        self.headline = _load_font(_SANS_BOLD_CANDIDATES, 12)
        self.body = _load_font(_SANS_CANDIDATES, 10)
        self.footer = _load_font(_SANS_CANDIDATES, 10)


# ---------------------------------------------------------------------------
# Text helpers: measuring and greedy word wrap using real font metrics.
# ---------------------------------------------------------------------------

def text_w(font, text):
    """Pixel width of `text` in `font` (no trailing space)."""
    return font.getlength(text)


def text_h(font, text="Ag"):
    """Pixel height of one line of `font` (ascent + descent)."""
    box = font.getbbox(text)
    return box[3] - box[1]


def wrap(font, text, max_w):
    """Greedy word wrap; returns a list of lines, each <= max_w wide.
    A single over-long word is placed on its own line rather than dropped.
    """
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        current = ""
        for word in words:
            trial = word if not current else current + " " + word
            if text_w(font, trial) <= max_w or not current:
                current = trial
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
    return lines


def draw_centered(draw, cx, y, text, font, fill):
    """Draw `text` centred on x=cx with its top at y. Returns its width."""
    w = text_w(font, text)
    draw.text((cx - w / 2, y), text, font=font, fill=fill)
    return w


# ---------------------------------------------------------------------------
# The 45 verified stories, transcribed from SOURCES.md.
# Headlines are set in caps; bodies keep every fact and figure as reported.
# ---------------------------------------------------------------------------

LEAD_HEADLINE = "WARREN BUFFETT DIES AT 96"
LEAD_BODY = (
    "Warren Buffett, the legendary investor who built Berkshire Hathaway "
    "into a $1.2 trillion empire, died peacefully on Tuesday at 96. He led "
    "the firm for six decades; Greg Abel took over as CEO in January."
)

# Each entry: (section name, [(headline, body), ...])
SECTIONS = [
    ("UNITED STATES", [
        ("SCHUMER KEEPS SENATE LEADERSHIP",
         "Senate Democrats re-elected Chuck Schumer as leader 38-12 over "
         "Chris Van Hollen. He becomes majority leader on 3 January with a "
         "56-seat majority, the largest in 17 years."),
        ("STORM DROWNS SOUTHERN CALIFORNIA",
         "An atmospheric river dumped nearly 10 inches of rain on Ventura "
         "County in 24 hours. A 72-year-old man was swept from his home "
         "and is missing, presumed dead; Gov. Gavin Newsom declared a "
         "state of emergency in six counties."),
        ("HOUSE PASSES PERMITTING REFORM",
         "The House passed the bipartisan American Affordability and Jobs "
         "Act 249-176, speeding approvals to build energy, transport and "
         "housing projects."),
        ("HUANG PRESSED OVER CHINA SPY FEARS",
         "Republican lawmakers accused Nvidia CEO Jensen Huang of "
         "evasiveness over China espionage concerns as scrutiny of the "
         "chipmaker's ties to Beijing grows."),
        ("US SATISFACTION AT JUST 18%",
         "A Gallup poll put US satisfaction at 18%, one of the lowest "
         "readings in the survey's history, as voters sour on the economy "
         "and Washington."),
        ("AI FINDS FLAWS IN US ENCRYPTION",
         "An Anthropic AI system identified theoretical weaknesses in two "
         "federal encryption standards, raising questions about the "
         "security of government data."),
        ("JOHN WAYNE NAME STRIPPED FROM AIRPORT",
         "Orange County stripped Hollywood star John Wayne's name from its "
         "airport over his 1971 remarks about Black people and Native "
         "Americans."),
        ("LA RIVER RESCUE AFTER FLOOD STUNT",
         "More than 100 Los Angeles firefighters and two helicopters spent "
         "68 minutes searching the LA River after a rafting stunt during "
         "Tuesday's floods."),
        ("US OIL RESERVE AT 44-YEAR LOW",
         "The Strategic Petroleum Reserve fell to about 270.5 million "
         "barrels, its lowest since August 1982, after releases of about "
         "172 million barrels."),
    ]),
    ("RUSSIA & UKRAINE", [
        ("RUSSIAN STRIKES KILL 24 IN UKRAINE",
         "Russian drone and missile strikes killed at least 24 people and "
         "injured more than 90 across Ukraine on 2 December. A drone "
         "damaged Germany's embassy in Kyiv; no staff were hurt."),
        ("BRITISH ENVOY'S HOME HIT IN KYIV",
         "Russian strikes on 1 December damaged the British ambassador's "
         "residence in Kyiv. Ukraine said Russia launched 105 drones, four "
         "ballistic and 36 cruise missiles; 76 drones and 29 cruise "
         "missiles were intercepted."),
        ("ESTONIA SHUTS BORDER WITH RUSSIA",
         "Estonia closed all road crossings with Russia from 1 December "
         "after foiled arson plots on defence firms it blames on Russian "
         "military intelligence. The closure lasts at least six months."),
        ("RUBIO WARNS OF SPREADING DANGER",
         "US Secretary of State Marco Rubio warned NATO foreign ministers "
         "this week of a \u201cmetastasizing\u201d danger from Russian "
         "sabotage across Europe."),
        ("35 JET DRONES AIMED AT KYIV",
         "Ukraine's air force said Russia used 35 jet-powered attack "
         "drones on 2 December, almost all aimed at Kyiv, in one of the "
         "heaviest single-day drone waves of the war."),
        ("SABOTAGE IN EUROPE UP 16%",
         "Russian sabotage incidents in Europe rose 16% in the year to "
         "September 2026, a new IISS report says, with the Baltic states "
         "recording 18 incidents."),
    ]),
    ("CHINA", [
        ("KIM GETS RED CARPET IN BEIJING",
         "Kim Jong Un arrived in Beijing on 1 December for his first state "
         "visit to China in 15 years, greeted with a 21-gun salute. Xi "
         "Jinping pledged closer economic and political ties."),
        ("CHINA TESTED SPACE WEAPON",
         "China tested a new space weapon in low Earth orbit in October, "
         "Reuters reported on 1 December, citing four sources. Beijing has "
         "not commented on the report."),
        ("CHINA LAUNCHES SPACE LAB PROTOTYPE",
         "China launched a commercial space experiment complex on "
         "2 December: two AZSPACE craft, DEAR-6 and DEAR-11, carrying "
         "600 kg of instruments for in-orbit tests."),
        ("TRUMP-XI EYE G20 MEETING IN MIAMI",
         "Presidents Trump and Xi are expected to meet again on the "
         "sidelines of the G20 summit in Miami, weeks after Xi hosted "
         "Trump and Putin for three-way talks in Shenzhen."),
        ("XI HOSTED TRUMP AND PUTIN",
         "Xi Jinping hosted Donald Trump and Vladimir Putin for "
         "unprecedented three-way talks in Shenzhen last week, a first for "
         "the three leaders."),
        ("CHINA HOLDS 98% OF NORTH KOREA TRADE",
         "China controls about 98% of North Korea's foreign trade, South "
         "Korean figures show, and a new cross-border bridge opened in "
         "October."),
    ]),
    ("INDONESIA", [
        ("RUPIAH HITS RECORD LOW",
         "The rupiah hit a fresh record low of 18,414 per dollar on "
         "2 December, Asia's worst-performing currency this year. "
         "President Prabowo lashed out at those \u201cpraying for the "
         "collapse of rupiah\u201d."),
        ("PRABOWO: NO FUEL IMPORTS IN 4 YEARS",
         "President Prabowo said Indonesia will stop importing fuel within "
         "three to four years and sugar within two to three, speaking at a "
         "1,935-tonne garlic harvest in East Lombok on 2 December."),
        ("NEW ASIA FORUM OPENS IN BALI",
         "The inaugural New Asia Forum opens 3 December at The Mulia in "
         "Nusa Dua, Bali, aiming to mobilise US$30 billion in investment "
         "across Asia, with over 1,000 leaders expected."),
        ("ACEH FLAG FLIES FOR ONE DAY",
         "The government will allow Aceh's crescent-and-star flag to fly "
         "for one day, on 4 December, for the 50th anniversary of the Free "
         "Aceh Movement, smaller than the national flag."),
        ("PRABOWO OPENS ICMI CONGRESS",
         "President Prabowo opened the eighth congress of the Indonesian "
         "Muslim Scholars Association (ICMI) at the State Palace on "
         "1 December, attended by 500 scholars."),
        ("AIR FORCE ADDS HEAVY-LIFT SQUADRON",
         "The Air Force stood up Air Squadron 30 to boost strategic "
         "airlift for defence and humanitarian missions across the "
         "archipelago, its chief said on 1 December."),
    ]),
    ("EUROPE", [
        ("SANCHEZ QUITS AFTER SPAIN VOTE",
         "Pedro Sanchez resigned as Socialist leader after the 29 November "
         "election gave the PP 132 seats and Vox 52, a combined majority "
         "of 184. Feijoo is set to become PM; parliament convenes "
         "23 December."),
        ("MICHAEL CAINE DIES AT 93",
         "Sir Michael Caine, the two-time Oscar winner whose career spanned "
         "seven decades and over 130 films, died peacefully at home in "
         "London on 1 December. He was 93."),
        ("WORD OF THE YEAR: SLOPAGANDA",
         "Oxford named \u201cslopaganda\u201d its Word of the Year 2026: "
         "low-quality propaganda made with generative AI and spread "
         "online. Usage rose 1,300% in a year."),
        ("UK PARLIAMENT BANS SMART GLASSES",
         "Britain's Parliament banned smart glasses on its grounds, "
         "joining a wider crackdown on wearable recording devices in "
         "sensitive spaces."),
        ("LATVIA TIGHTENS RUSSIAN BORDER",
         "Latvia tightened security on its border with Russia as Estonia "
         "shut its crossings, part of new precautions along NATO's eastern "
         "flank against alleged sabotage."),
    ]),
    ("MIDDLE EAST", [
        ("BRENT TOPS $96 ON HORMUZ MINES",
         "Brent crude topped $96 a barrel on 2 December after Iran said "
         "two more tankers struck mines in the Strait of Hormuz. Iran's "
         "Revolutionary Guards had reported three tankers hit the day "
         "before."),
        ("HOUTHIS HIT SAUDI GAS PLANT",
         "Yemen's Houthis claimed a drone attack on a gas facility in "
         "Khamis Mushait, Saudi Arabia, on 30 November. Saudi authorities "
         "confirmed a limited fire with no casualties and no disruption."),
        ("UN: ISRAEL MAY HAVE COMMITTED WAR CRIMES",
         "A UN human rights report found reasonable grounds to believe "
         "Israel committed war crimes and crimes against humanity in "
         "Lebanon since March; Hezbollah attacks could also amount to war "
         "crimes. Israel rejected the report."),
        ("SAUDI INTERCEPTS MISSILES AT RIYADH",
         "Saudi air defences intercepted Houthi cruise missiles aimed at "
         "Riyadh on 1 December, the Saudi-led coalition said, as the "
         "Houthis claimed attacks on the airport and energy sites."),
        ("HOUTHIS THREATEN JEDDAH PORT",
         "The Houthis claimed attacks on Jeddah port and gas facilities in "
         "Saudi Arabia's Eastern Province, escalating strikes after "
         "coalition forces hit Yemen's Ras Isa fuel port on 29 November."),
        ("IRAN THREATENS OIL SHIPS AND PIPES",
         "Iran's parliament speaker Qalibaf said Tehran would go after oil "
         "on ships, at docks and in pipelines if the US naval blockade of "
         "Iranian crude continues."),
    ]),
    ("REST OF THE WORLD", [
        ("INDIA PASSES DELIMITATION BILL",
         "India's Lok Sabha passed the Delimitation Bill 363-166 on "
         "1 December, raising the lower house to 850 seats and locking in "
         "a 33% quota for women. The Rajya Sabha takes it up next."),
        ("BOAT DISASTER OFF MAURITANIA",
         "At least 50 Senegalese migrants died and dozens went missing "
         "after a boat carrying about 300 people capsized off Mauritania "
         "on 1 December en route to Spain's Canary Islands."),
        ("GUKESH STOPS THE SLIDE AT 2.5-4.5",
         "Gukesh drew game 7 of the World Championship in 48 moves in "
         "Geneva on 2 December, ending Sindarov's two-game winning run. "
         "The Uzbek challenger still leads 4.5-2.5; game 8 is on "
         "3 December."),
        ("ITALY WIN FOURTH DAVIS CUP IN A ROW",
         "Italy beat Spain 2-1 in the Davis Cup final in Bologna on "
         "29 November, Musetti and Vavassori winning the deciding doubles "
         "6-2, 7-5 over Alcaraz and Granollers."),
        ("BOUGAINVILLE VOWS TO FIGHT ON",
         "Bougainville President Toroama vowed to keep pursuing "
         "independence after Papua New Guinea's parliament voted against "
         "ratifying the 97.7% independence vote."),
        ("NASA GROWS FRUIT IN SPACE CHAMBERS",
         "NASA scientists grew strawberries, cucumbers and melons in "
         "chambers mimicking life on the International Space Station, a "
         "step toward feeding long space missions."),
    ]),
]

# "By the numbers" strip: (big figure, caption), from SOURCES.md.
NUMBERS = [
    ("96", "Buffett dies at 96"),
    ("38-12", "Schumer leadership vote"),
    ("24", "killed in Russian strikes"),
    ("363", "votes for India bill"),
    ("18,414", "rupiah record low"),
    ("$96", "Brent crude tops $96"),
    ("4.5-2.5", "Sindarov leads Gukesh"),
    ("50", "dead off Mauritania"),
]

MASTHEAD = "THE WORLD IN ONE PAGE"
DATELINE = (
    "THURSDAY, 3 DECEMBER 2026   |   45 STORIES FROM SEVEN REGIONS   |   "
    "ONE PAGE, THE WHOLE WORLD"
)
FOOTER = (
    "Sources: Reuters, AP, BBC, AFP, NYT, ANTARA, The Hindu, CNN, "
    "Berkshire Hathaway   |   Compiled 3 December 2026"
)

# ---------------------------------------------------------------------------
# Column layout. Stories flow in reading order down each column; a section
# header is never left stranded at the bottom of a column without its
# first story. If the stories overflow, bodies are shortened at a word
# boundary and the layout is retried with a smaller limit.
# ---------------------------------------------------------------------------

HEADLINE_LEADING = 14   # px between headline baselines
BODY_LEADING = 12       # px between body baselines
STORY_GAP = 5           # px after each story
SECTION_GAP = 15        # px taken by a section header + its rule


def col_width():
    return (CONTENT_W - GUTTER * (COLUMNS - 1)) // COLUMNS


def col_x(i):
    return MARGIN + i * (col_width() + GUTTER)


def shorten(body, limit):
    """Trim `body` to at most `limit` chars, at a word boundary."""
    if len(body) <= limit:
        return body
    cut = body[:limit].rsplit(" ", 1)[0]
    return cut + "..."


def _story_height(fonts, headline, body):
    """Height in px of one story block (headline + body + gap)."""
    hl = wrap(fonts.headline, headline, col_width())
    bl = wrap(fonts.body, body, col_width())
    return len(hl) * HEADLINE_LEADING + 2 + len(bl) * BODY_LEADING + STORY_GAP


def flow(fonts, body_limit, top):
    """Lay out all 44 section stories into columns.

    Returns a list of drawing instructions
    ("header", x, y, text) / ("story", x, y, headline_lines, body_lines)
    or None when the stories do not fit above COLUMN_FLOOR.
    """
    width = col_width()
    items = []
    col = 0
    y = top
    for section, stories in SECTIONS:
        first_h = _story_height(
            fonts, stories[0][0], shorten(stories[0][1], body_limit)
        )
        # Keep the header with its first story.
        if y + SECTION_GAP + first_h > COLUMN_FLOOR:
            col += 1
            y = top
            if col >= COLUMNS:
                return None
        items.append(("header", col_x(col), y, section))
        y += SECTION_GAP
        for headline, body in stories:
            text = shorten(body, body_limit)
            h = _story_height(fonts, headline, text)
            if y + h > COLUMN_FLOOR:
                col += 1
                y = top
                if col >= COLUMNS:
                    return None
                # The section header travels with the story it introduces.
                items.append(("header", col_x(col), y, section))
                y += SECTION_GAP
            hl = wrap(fonts.headline, headline, width)
            bl = wrap(fonts.body, text, width)
            items.append(("story", col_x(col), y, hl, bl))
            y += h
    return items


def fit_columns(fonts, top):
    """Try progressively shorter bodies until everything fits."""
    for limit in (150, 130, 115, 100, 90, 80, 70, 60, 50):
        items = flow(fonts, limit, top)
        if items is not None:
            return items, limit
    raise RuntimeError("stories do not fit even with minimal bodies")


# ---------------------------------------------------------------------------
# Page drawing, top to bottom: masthead, lead box, numbers strip, columns,
# footer. Every y position is computed from the font metrics above it, so
# nothing is positioned by magic numbers alone.
# ---------------------------------------------------------------------------

def draw_masthead(draw, fonts):
    """Masthead + dateline + double rule. Returns the y below the rules."""
    y = 26
    draw_centered(draw, PAGE_W // 2, y, MASTHEAD, fonts.masthead, INK)
    y += text_h(fonts.masthead) + 6
    draw_centered(draw, PAGE_W // 2, y, DATELINE, fonts.dateline, INK)
    y += text_h(fonts.dateline) + 8
    draw.line([(MARGIN, y), (PAGE_W - MARGIN, y)], fill=RULE, width=2)
    y += 4
    draw.line([(MARGIN, y), (PAGE_W - MARGIN, y)], fill=RULE, width=1)
    return y + 10


def draw_lead(draw, fonts, y0):
    """Lead story box. Returns the y below the box."""
    inner_x = MARGIN + 14
    inner_w = CONTENT_W - 28
    head_lines = wrap(fonts.lead_head, LEAD_HEADLINE, inner_w)
    body_lines = wrap(fonts.lead_body, LEAD_BODY, inner_w)
    box_h = (
        12
        + text_h(fonts.kicker)
        + 6
        + len(head_lines) * (text_h(fonts.lead_head) + 4)
        + 8
        + len(body_lines) * (text_h(fonts.lead_body) + 5)
        + 12
    )
    draw.rectangle(
        [MARGIN, y0, PAGE_W - MARGIN, y0 + box_h], outline=INK, width=2
    )
    y = y0 + 12
    draw.text((inner_x, y), "LEAD STORY", font=fonts.kicker, fill=RED)
    y += text_h(fonts.kicker) + 6
    for line in head_lines:
        draw.text((inner_x, y), line, font=fonts.lead_head, fill=INK)
        y += text_h(fonts.lead_head) + 4
    y += 8
    for line in body_lines:
        draw.text((inner_x, y), line, font=fonts.lead_body, fill=INK)
        y += text_h(fonts.lead_body) + 5
    return y0 + box_h


def draw_numbers_strip(draw, fonts, y0):
    """Dark 'By the numbers' strip with the 8 figures in two rows of 4.
    Returns the y below the strip."""
    strip_h = 46
    draw.rectangle(
        [MARGIN, y0, PAGE_W - MARGIN, y0 + strip_h], fill=BAR
    )
    label = "BY THE NUMBERS"
    label_w = text_w(fonts.strip_label, label)
    label_x = MARGIN + 12
    # Two rows of four figures each, centred in the space right of the label.
    area_x0 = label_x + label_w + 16
    area_x1 = PAGE_W - MARGIN - 8
    area_cx = (area_x0 + area_x1) // 2
    row_h = text_h(fonts.strip_item) + 3
    for row, group in enumerate((NUMBERS[:4], NUMBERS[4:])):
        parts = ["%s  %s" % (figure, caption) for figure, caption in group]
        line = "    |    ".join(parts)
        row_y = y0 + 6 + row * row_h
        draw_centered(draw, area_cx, row_y, line, fonts.strip_item, PAPER)
    # Label, vertically centred against the two rows.
    label_y = y0 + (strip_h - text_h(fonts.strip_label)) // 2
    draw.text((label_x, label_y), label, font=fonts.strip_label, fill=GOLD)
    return y0 + strip_h


def draw_columns(draw, fonts, items):
    """Draw the flowed section headers and stories."""
    width = col_width()
    for item in items:
        if item[0] == "header":
            _, x, y, section = item
            draw.text((x, y), section, font=fonts.section, fill=RED)
            draw.line(
                [(x, y + text_h(fonts.section) + 3),
                 (x + width, y + text_h(fonts.section) + 3)],
                fill=RED, width=1,
            )
        else:
            _, x, y, hl_lines, bl_lines = item
            yy = y
            for line in hl_lines:
                draw.text((x, yy), line, font=fonts.headline, fill=INK)
                yy += HEADLINE_LEADING
            yy += 2
            for line in bl_lines:
                draw.text((x, yy), line, font=fonts.body, fill=INK)
                yy += BODY_LEADING


def draw_footer(draw, fonts):
    # Hairline separating the columns from the source line, then the
    # footer itself, kept clear of the inner page border at y=1007.
    draw.line(
        [(MARGIN, FOOTER_Y - 6), (PAGE_W - MARGIN, FOOTER_Y - 6)],
        fill=GREY, width=1,
    )
    draw_centered(draw, PAGE_W // 2, FOOTER_Y, FOOTER, fonts.footer, GREY)


def render():
    """Build the whole page. Returns (image, body_limit_used)."""
    fonts = Fonts()
    image = Image.new("RGB", (PAGE_W, PAGE_H), PAPER)
    draw = ImageDraw.Draw(image)
    # Double outer border.
    draw.rectangle([10, 10, PAGE_W - 11, PAGE_H - 11], outline=INK, width=2)
    draw.rectangle([16, 16, PAGE_W - 17, PAGE_H - 17], outline=INK, width=1)

    y = draw_masthead(draw, fonts)
    y = draw_lead(draw, fonts, y)
    y = draw_numbers_strip(draw, fonts, y + 8)
    items, limit = fit_columns(fonts, y + 10)
    draw_columns(draw, fonts, items)
    draw_footer(draw, fonts)
    return image, limit


def story_count():
    total = 1  # the lead story
    for _section, stories in SECTIONS:
        total += len(stories)
    return total


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(
        os.getcwd(), "out"
    )
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    image, limit = render()
    image.save(out_path, format="PNG")
    with open(out_path, "rb") as fh:
        data = fh.read()
    digest = hashlib.sha256(data).hexdigest()
    print("wrote %s (%d bytes, sha256 %s)" % (out_path, len(data), digest))
    print("stories: %d (body limit %d chars)" % (story_count(), limit))
    if len(data) > 1024 * 1024:
        print("ERROR: PNG exceeds 1 MiB", file=sys.stderr)
        sys.exit(1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
