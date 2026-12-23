"""Generate the "How it fits your flow" diagram in light and dark versions.

Usage, from the repo root:
    python3 scripts/flow-diagram.py

Writes, for each theme (light, dark):
- images/flow-<theme>.svg: the static swimlane diagram, also served when the reader prefers reduced motion
- images/flow-<theme>-animated.svg: the same diagram walking through the flow in a loop, with a step caption
- images/flow-<theme>-mobile.svg: a stacked, top-to-bottom version for narrow screens
Edit the layout or palettes here, never the SVGs.

What the diagram must keep accurate:
- The card is tokenized in the browser, directly with the payment provider (Checkout.com or Stripe).
  That call is not part of the Faye API, so it sits in its own "Payment provider" lane, outside Faye,
  and the card never passes through the partner platform lane.
- The provider returns the payment token, which the partner's platform uses to purchase.
- The partner's backend sends the quote hash and payment token to POST /v2/purchase.
  Faye charges the card, issues the policy, and emails the traveller.
"""
from pathlib import Path

SANS = "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

PALETTES = {
    "light": dict(
        bg="#ffffff", text="#2a0d3a", muted="#8f7f9e", divider="#f2d6c4", arrow="#7c4ddb",
        ui_fill="#e2ecfd", node_fill="#ffffff", node_stroke="#e4dbf2",
        api_fill="#ebe3fb", badge_fill="#2a0d3a", badge_text="#ffffff",
        ext_fill="#fdf0e8", ext_badge="#8f7f9e", icon="#7c4ddb",
        issued_stroke="#ddd0f5", issued_fill="#faf7ff", issued_head="#7c4ddb",
        check_fill="#7c4ddb", check_mark="#ffffff",
    ),
    "dark": dict(
        bg="#0b0c0e", text="#efe9f8", muted="#9d8fb0", divider="#3b2f4a", arrow="#b9a2ff",
        ui_fill="#1c2633", node_fill="#1a1424", node_stroke="#3d3150",
        api_fill="#2c2141", badge_fill="#c0b0ff", badge_text="#1a1424",
        ext_fill="#241e1a", ext_badge="#9d8fb0", icon="#b9a2ff",
        issued_stroke="#3d3150", issued_fill="#16111f", issued_head="#c0b0ff",
        check_fill="#b9a2ff", check_mark="#1a1424",
    ),
}

# Lane colors follow the Faye palette used on the Overview: UI sky, provider peach, platform white, Faye lavender.

# Lucide icon paths (24 x 24 grid).
ICONS = {
    "send": '<path d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/><path d="m21.854 2.147-10.94 10.939"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "card": '<rect width="20" height="14" x="2" y="5" rx="2"/><path d="M2 10h20"/>',
    "check": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "lock": '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
}

ISSUED_STEPS = ["Charges the card", "Issues the policy", "Emails the traveller"]

# Line styles, shared by the diagram and its key.
STYLES = {"request": None, "result": "5 4", "next": "2 5"}
KEY = [("request", "Request"), ("result", "Result shown in your UI"), ("next", "Traveller's next step")]

DESC = ('The traveller selects a trip in your UI. Your platform sends the trip details to the Faye API (call 1) and '
        'gets back offers and a quote hash, which it shows in your insurance panel. At checkout, the browser sends '
        'the card directly to your payment provider, Checkout.com or Stripe (call 2, outside Faye), which returns a '
        'payment token to your platform. Your platform sends the quote hash and payment token to the Faye API to '
        'purchase the policy (call 3). Faye charges the card, issues the policy, and emails the traveller, and your '
        'confirmation page shows the policy.')


class Canvas:
    """Collects SVG elements and draws the shared pieces: text, arrows, icons, badges, checklist, key."""

    def __init__(self, theme, w, h):
        self.c = c = PALETTES[theme]
        self.out, self.boxes, self.paths, self.badges = [], {}, {}, []
        self.add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
                 f'role="img" aria-labelledby="title desc">')
        self.add('<title id="title">How Faye fits your booking flow</title>')
        self.add(f'<desc id="desc">{DESC}</desc>')
        self.add(f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                 f'orient="auto-start-reverse"><path d="M0 0 10 5 0 10z" fill="{c["arrow"]}"/></marker></defs>')

    def add(self, s):
        self.out.append(s)

    def text(self, x, y, s, size=14, weight=500, fill=None, anchor="start", family=SANS, attrs="", inner=""):
        self.add(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
                 f'fill="{fill or self.c["text"]}" text-anchor="{anchor}"{attrs}>{inner}{s}</text>')

    def label(self, x, y, s, anchor="start"):
        self.text(x, y, s, 11.5, 600, self.c["arrow"], anchor)

    def line(self, d, style="request", both=False, name=None):
        if name:
            self.paths[name] = d
        dash = STYLES[style]
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        start = ' marker-start="url(#a)"' if both else ""
        self.add(f'<path d="{d}" fill="none" stroke="{self.c["arrow"]}" stroke-width="1.6"{extra}{start} '
                 f'marker-end="url(#a)"/>')

    def icon(self, name, x, y, scale, color):
        self.add(f'<g transform="translate({x} {y}) scale({scale})" fill="none" stroke="{color}" stroke-width="2" '
                 f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')

    def badge(self, x, y, n, external=False):
        c = self.c
        fill, color = (c["ext_badge"], c["bg"]) if external else (c["badge_fill"], c["badge_text"])

        def draw():
            self.add(f'<rect x="{x - 8}" y="{y - 9}" width="20" height="20" rx="5" fill="{fill}"/>')
            self.text(x + 2, y + 5, str(n), 11.5, 700, color, anchor="middle")
        draw()
        self.badges.append(draw)

    def rect(self, key, x, y, w, h, rx, fill, stroke=None, width=1.2):
        self.boxes[key] = (x, y, w, h, rx)
        s = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{s}/>')

    def checklist(self, x, y):
        c = self.c
        for i, step in enumerate(ISSUED_STEPS):
            ry = y + i * 21
            self.add(f'<circle cx="{x + 7}" cy="{ry - 4}" r="7" fill="{c["check_fill"]}"/>')
            self.add(f'<path d="M{x + 3.5} {ry - 4} l2.5 2.5 l4.5 -5" fill="none" stroke="{c["check_mark"]}" '
                     f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
            self.text(x + 22, ry, step, 13, 600)

    def key(self, x, y, row=True):
        """The line-style key, in a row or a column."""
        for style, name in KEY:
            dash = STYLES[style]
            extra = f' stroke-dasharray="{dash}"' if dash else ""
            self.add(f'<path d="M{x} {y - 4} h28" fill="none" stroke="{self.c["arrow"]}" stroke-width="1.6"{extra} '
                     f'marker-end="url(#a)"/>')
            self.text(x + 38, y, name, 12, 500, self.c["muted"])
            if row:
                x += 38 + len(name) * 6.6 + 30
            else:
                y += 24

    def svg(self):
        return "\n".join(self.out + ["</svg>"])


# ---------------------------------------------------------------------------------------------------------
# Swimlane diagram (wide screens)

W, H = 1160, 590
UI_Y, UI_H, UI_W = 24, 84, 150     # Partner UI
PROV_Y, PROV_H = 172, 52           # Payment provider (outside Faye)
PLAT_Y = 304                       # Partner platform (your backend)
API_Y = 448                        # Faye API
BOX_H, BOX_W = 44, 180
DIV_EXT, DIV_HOOD, DIV_API, DIV_KEY = 148, 264, 392, 542
KEY_Y = 574

COL = {"select": 175, "panel": 385, "checkout": 640, "confirm": 960}   # UI box left edges
CENTER = {k: v + UI_W / 2 for k, v in COL.items()}
QUOTE_X = CENTER["select"] - BOX_W / 2        # Get quotes and call 1, under Select trip
PURCHASE_X = CENTER["checkout"] - BOX_W / 2   # Purchase policy and call 3, under Checkout
TOKEN_X = 740                                 # Tokenize card, right of the Checkout -> Purchase policy arrow
TOKEN_LINE = 770                              # Checkout -> Tokenize card -> Purchase policy, one straight line
ISSUED_W, ISSUED_H = 200, 100
ISSUED_X = COL["confirm"] + UI_W / 2 - ISSUED_W / 2   # centered under Confirmation page


def swimlanes(theme, animated=False):
    d = Canvas(theme, W, H)
    c = d.c

    def divider(y, label=None):
        d.add(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="{c["divider"]}" stroke-width="1"/>')
        if label:
            d.text(0, y - 6, label, 12, 500, c["muted"])

    # Lanes
    d.text(0, UI_Y + UI_H / 2 + 5, "Partner UI", 14, 600)
    divider(DIV_EXT, "Under the hood")
    d.text(0, PROV_Y + 22, "Payment", 14, 600)
    d.text(0, PROV_Y + 40, "provider", 14, 600)
    divider(DIV_HOOD)
    d.text(0, PLAT_Y + 20, "Partner", 14, 600)
    d.text(0, PLAT_Y + 38, "platform", 14, 600)
    divider(DIV_API)
    d.text(0, API_Y + BOX_H / 2 + 5, "Faye API", 14, 600)
    divider(DIV_KEY)

    # Partner UI: filled cards, no borders
    def ui_box(key, label, icon_name):
        x = COL[key]
        d.rect(label, x, UI_Y, UI_W, UI_H, 12, c["ui_fill"])
        d.icon(icon_name, x + UI_W / 2 - 9, UI_Y + 18, 0.75, c["icon"])
        d.text(x + UI_W / 2, UI_Y + 62, label, 14, 600, anchor="middle")

    ui_box("select", "Select trip", "send")
    ui_box("panel", "Insurance panel", "shield")
    ui_box("checkout", "Checkout", "card")
    ui_box("confirm", "Confirmation page", "check")

    # Payment provider: card tokenization, outside the Faye API
    d.rect("Tokenize card", TOKEN_X, PROV_Y, BOX_W, PROV_H, 10, c["ext_fill"])
    d.icon("lock", TOKEN_X + 46, PROV_Y + 10, 0.6, c["muted"])
    d.text(TOKEN_X + 66, PROV_Y + 23, "Tokenize card", 14, 600)
    d.text(TOKEN_X + BOX_W / 2, PROV_Y + 41, "Checkout.com or Stripe", 11.5, 500, c["muted"], anchor="middle")
    d.badge(TOKEN_X, PROV_Y, 2, external=True)

    # Partner platform and Faye API boxes
    def node(x, y, label, fill, stroke=None, family=SANS, size=14):
        d.rect(label, x, y, BOX_W, BOX_H, 10, fill, stroke)
        d.text(x + BOX_W / 2, y + BOX_H / 2 + 5, label, size, 600, anchor="middle", family=family)

    node(QUOTE_X, PLAT_Y, "Get quotes", c["node_fill"], c["node_stroke"])
    node(PURCHASE_X, PLAT_Y, "Purchase policy", c["node_fill"], c["node_stroke"])
    node(QUOTE_X, API_Y, "POST /v2/quote/multi", c["api_fill"], family=MONO, size=12.5)
    d.badge(QUOTE_X, API_Y, 1)
    node(PURCHASE_X, API_Y, "POST /v2/purchase", c["api_fill"], family=MONO, size=12.5)
    d.badge(PURCHASE_X, API_Y, 3)

    # What Faye does on purchase, centered on the arrow from POST /v2/purchase
    iy = API_Y + BOX_H / 2 - ISSUED_H / 2
    d.rect("issued", ISSUED_X, iy, ISSUED_W, ISSUED_H, 14, c["issued_fill"], c["issued_stroke"], 1)
    d.text(ISSUED_X + 18, iy + 22, "THEN FAYE", 10.5, 700, c["issued_head"])
    d.checklist(ISSUED_X + 18, iy + 44)

    # Arrows
    sx, px, cx, fx = CENTER["select"], CENTER["panel"], CENTER["checkout"], CENTER["confirm"]
    mid_ui = UI_Y + UI_H / 2
    plat_mid = PLAT_Y + BOX_H / 2
    lab_y = DIV_HOOD + 24                         # labels just above the platform lane
    api_y1, api_y2 = DIV_API + 20, DIV_API + 36   # what each Faye call sends and returns

    d.line(f"M{COL['select'] + UI_W + 2} {mid_ui} H{COL['panel'] - 4}", "next")
    d.line(f"M{COL['panel'] + UI_W + 2} {mid_ui} H{COL['checkout'] - 4}", "next", name="panel-checkout")
    d.line(f"M{COL['checkout'] + UI_W + 2} {mid_ui} H{COL['confirm'] - 4}", "next")

    # 1. Quote
    d.line(f"M{sx} {UI_Y + UI_H} V{PLAT_Y - 3}", name="select-quote")
    d.label(sx + 8, lab_y, "trip details")
    d.line(f"M{sx} {PLAT_Y + BOX_H + 3} V{API_Y - 12}", both=True, name="quote-api")
    d.label(sx + 8, api_y1, "↓ trip details")
    d.label(sx + 8, api_y2, "↑ offers + quote hash")
    d.line(f"M{QUOTE_X + BOX_W} {plat_mid} H{px - 10} Q{px} {plat_mid} {px} {plat_mid - 10} V{UI_Y + UI_H + 3}",
           "result", name="offers")
    d.label(px + 8, lab_y, "offers")

    # 2. Tokenize: the card goes from the browser to the provider, and the token goes on to your platform
    d.line(f"M{TOKEN_LINE} {UI_Y + UI_H} V{PROV_Y - 3}", name="card")
    d.label(TOKEN_LINE + 8, DIV_EXT - 14, "card")
    d.line(f"M{TOKEN_LINE} {PROV_Y + PROV_H} V{PLAT_Y - 3}", name="token")
    d.label(TOKEN_LINE + 8, lab_y, "token")

    # 3. Purchase
    d.line(f"M{cx} {UI_Y + UI_H} V{PLAT_Y - 3}", name="checkout-purchase")
    d.label(cx - 8, lab_y, "selected quote", anchor="end")
    d.line(f"M{cx} {PLAT_Y + BOX_H + 3} V{API_Y - 12}", both=True, name="purchase-api")
    d.label(cx + 8, api_y1, "↓ quote hash + token")
    d.label(cx + 8, api_y2, "↑ policy")
    d.line(f"M{PURCHASE_X + BOX_W} {API_Y + BOX_H / 2} H{ISSUED_X - 4}", name="api-issued")
    d.line(f"M{PURCHASE_X + BOX_W} {plat_mid} H{fx - 10} Q{fx} {plat_mid} {fx} {plat_mid - 10} V{UI_Y + UI_H + 3}",
           "result", name="policy")
    d.label(fx + 8, lab_y, "policy")

    d.key(0, KEY_Y)

    if animated:
        animate(d)
        for draw in d.badges:  # keep the call numbers above the highlights
            draw()
    return d.svg()


# Animation: one loop of the booking flow. Each step is (start second, kind, target, duration).
# "box" lights up a box; "move" sends a dot along an arrow ("back" runs it in reverse).
CYCLE = 18
TIMELINE = [
    (0.0, "box", "Select trip", 1.0),
    (1.0, "move", "select-quote", 0.8),
    (1.8, "box", "Get quotes", 0.7),
    (2.5, "move", "quote-api", 0.6),
    (3.1, "box", "POST /v2/quote/multi", 0.8),
    (3.9, "back", "quote-api", 0.6),
    (4.5, "move", "offers", 1.0),
    (5.5, "box", "Insurance panel", 1.0),
    (6.5, "move", "panel-checkout", 0.7),
    (7.2, "box", "Checkout", 0.8),
    (8.0, "move", "checkout-purchase", 0.9),
    (8.0, "move", "card", 0.6),
    (8.6, "box", "Tokenize card", 1.0),
    (9.6, "move", "token", 0.6),
    (10.2, "box", "Purchase policy", 0.8),
    (11.0, "move", "purchase-api", 0.6),
    (11.6, "box", "POST /v2/purchase", 0.8),
    (12.4, "move", "api-issued", 0.4),
    (12.8, "box", "issued", 1.4),
    (12.4, "back", "purchase-api", 0.6),
    (13.4, "move", "policy", 1.1),
    (14.5, "box", "Confirmation page", 2.4),
]

# The step caption in the key row: (start second, end second, text).
CAPTIONS = [
    (0.0, 7.2, "1 · Your platform gets quotes from Faye and shows the offers"),
    (7.2, 10.2, "2 · The browser tokenizes the card with your payment provider"),
    (10.2, 14.5, "3 · Your platform buys the policy from Faye"),
    (14.5, CYCLE, "The traveller sees the policy on your confirmation page"),
]


def animate(d):
    c = d.c
    # A hidden timer restarts the whole sequence when it ends, so every step loops with it.
    d.add(f'<rect width="0" height="0"><animate id="cycle" attributeName="x" from="0" to="0" '
          f'begin="0s;cycle.end" dur="{CYCLE}s"/></rect>')
    for start, kind, target, dur in TIMELINE:
        begin = f"cycle.begin+{start}s"
        if kind == "box":
            x, y, w, h, rx = d.boxes[target]
            d.add(f'<rect x="{x - 2}" y="{y - 2}" width="{w + 4}" height="{h + 4}" rx="{rx + 2}" fill="{c["arrow"]}" '
                  f'fill-opacity="0.12" stroke="{c["arrow"]}" stroke-width="2.5" opacity="0">'
                  f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.2;0.75;1" '
                  f'begin="{begin}" dur="{dur}s"/></rect>')
        else:
            reverse = ' keyPoints="1;0" keyTimes="0;1" calcMode="linear"' if kind == "back" else ""
            d.add(f'<circle r="6" fill="{c["arrow"]}" stroke="{c["bg"]}" stroke-width="2" opacity="0">'
                  f'<set attributeName="opacity" to="1" begin="{begin}" dur="{dur}s"/>'
                  f'<animateMotion path="{d.paths[target]}" begin="{begin}" dur="{dur}s"{reverse}/></circle>')
    for start, end, caption in CAPTIONS:
        d.text(W, KEY_Y, caption, 13, 600, c["arrow"], anchor="end", attrs=' opacity="0"',
               inner=f'<set attributeName="opacity" to="1" begin="cycle.begin+{start}s" dur="{end - start:.1f}s"/>')


# ---------------------------------------------------------------------------------------------------------
# Stacked diagram (narrow screens): the same flow as one column, each step tagged with its lane.

MW, M_PAD, M_BOX_H, M_GAP = 380, 20, 58, 46
M_ISSUED_H = M_BOX_H + 76
M_STEPS = [
    # (lane tag, title, kind, call number, arrow into the next step: (style, label))
    ("YOUR UI", "Select trip", "ui", None, ("request", "trip details")),
    ("YOUR PLATFORM", "Get quotes", "platform", None, ("request", "trip details")),
    ("FAYE API", "POST /v2/quote/multi", "api", 1, ("result", "offers + quote hash")),
    ("YOUR UI", "Insurance panel", "ui", None, ("next", None)),
    ("YOUR UI", "Checkout", "ui", None, ("request", "card, from the browser")),
    ("PAYMENT PROVIDER · OUTSIDE FAYE", "Tokenize card", "provider", 2, ("request", "token")),
    ("YOUR PLATFORM", "Purchase policy", "platform", None, ("request", "quote hash + token")),
    ("FAYE API", "POST /v2/purchase", "issued", 3, ("result", "policy")),
    ("YOUR UI", "Confirmation page", "ui", None, None),
]


def stacked(theme):
    heights = [M_ISSUED_H if step[2] == "issued" else M_BOX_H for step in M_STEPS]
    mh = M_PAD + sum(heights) + M_GAP * (len(M_STEPS) - 1) + 44 + 3 * 24
    d = Canvas(theme, MW, mh)
    c = d.c
    x, w, y = M_PAD, MW - 2 * M_PAD, M_PAD
    looks = {
        "ui": (c["ui_fill"], None, SANS, 14),
        "platform": (c["node_fill"], c["node_stroke"], SANS, 14),
        "api": (c["api_fill"], None, MONO, 13),
        "issued": (c["api_fill"], None, MONO, 13),
        "provider": (c["ext_fill"], None, SANS, 14),
    }
    for (tag, title, kind, call, arrow), h in zip(M_STEPS, heights):
        fill, stroke, family, size = looks[kind]
        d.rect(title, x, y, w, h, 12, fill, stroke)
        d.text(x + 18, y + 22, tag, 10, 700, c["muted"])
        d.text(x + 18, y + 43, title, size, 600, family=family)
        if kind == "provider":
            d.text(x + w - 16, y + 43, "Checkout.com or Stripe", 11.5, 500, c["muted"], anchor="end")
        if kind == "issued":
            d.add(f'<line x1="{x + 18}" y1="{y + 60}" x2="{x + w - 18}" y2="{y + 60}" stroke="{c["issued_stroke"]}"/>')
            d.text(x + 18, y + 80, "THEN FAYE", 10, 700, c["issued_head"])
            d.checklist(x + 120, y + 84)
        if call:
            d.badge(x + w - 14, y + 4, call, external=kind == "provider")
        y += h
        if arrow:
            style, label = arrow
            d.line(f"M{MW / 2} {y + 3} V{y + M_GAP - 3}", style)
            if label:
                d.label(MW / 2 + 10, y + M_GAP / 2 + 4, label)
            y += M_GAP
    d.add(f'<line x1="{x}" y1="{y + 22}" x2="{x + w}" y2="{y + 22}" stroke="{c["divider"]}"/>')
    d.key(x, y + 52, row=False)
    return d.svg()


if __name__ == "__main__":
    images = Path(__file__).resolve().parent.parent / "images"
    for theme in PALETTES:
        for suffix, content in (("", swimlanes(theme)), ("-animated", swimlanes(theme, True)),
                                ("-mobile", stacked(theme))):
            path = images / f"flow-{theme}{suffix}.svg"
            path.write_text(content + "\n")
            print("wrote", path)
