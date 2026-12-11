"""Generate the JOBSEARCH architecture diagram with Pillow.

Run from the repository root:
    python3 scripts/generate_architecture.py

The output is deterministic for a fixed Pillow version and DejaVu font set.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1800, 1240
OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "architecture.png"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

BG = "#0B1026"
PANEL = "#121B36"
CARD = "#EEF2FF"
TEXT = "#F5F7FF"
MUTED = "#AEBBD6"
INK = "#17213B"
BLUE = "#55B8FF"
TEAL = "#38D6C4"
PURPLE = "#C18AFF"
AMBER = "#FFC857"
GREEN = "#63E6A5"
RED = "#FF7D92"
BORDER = "#34425F"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """Load the selected DejaVu font."""
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FONT_DIR / name), size)


F_TITLE = font(39, True)
F_SUBTITLE = font(20)
F_SECTION = font(24, True)
F_CARD_TITLE = font(21, True)
F_BODY = font(18)
F_SMALL = font(16)
F_TINY = font(14)


def centered(
    draw: ImageDraw.ImageDraw,
    rect: tuple[int, int, int, int],
    lines: list[tuple[str, ImageFont.FreeTypeFont, str]],
    gap: int = 7,
) -> None:
    """Draw centered lines with explicit typography inside a rectangle."""
    heights = []
    for text, face, _ in lines:
        box = draw.textbbox((0, 0), text, font=face)
        heights.append(box[3] - box[1])
    total = sum(heights) + gap * (len(lines) - 1)
    y = rect[1] + (rect[3] - rect[1] - total) / 2
    for (text, face, color), height in zip(lines, heights, strict=True):
        box = draw.textbbox((0, 0), text, font=face)
        width = box[2] - box[0]
        draw.text(
            ((rect[0] + rect[2] - width) / 2, y - box[1]),
            text,
            font=face,
            fill=color,
        )
        y += height + gap


def fitted_font(
    draw: ImageDraw.ImageDraw, text: str, max_width: int, size: int, bold: bool = False
) -> ImageFont.FreeTypeFont:
    """Reduce typography only as needed to keep text inside its component."""
    while size > 12:
        face = font(size, bold)
        box = draw.textbbox((0, 0), text, font=face)
        if box[2] - box[0] <= max_width:
            return face
        size -= 1
    return font(12, bold)


def panel(
    draw: ImageDraw.ImageDraw,
    rect: tuple[int, int, int, int],
    title: str,
    subtitle: str,
    color: str,
) -> None:
    """Draw a titled architecture boundary."""
    draw.rounded_rectangle(rect, radius=20, fill=PANEL, outline=color, width=3)
    available = rect[2] - rect[0] - 44
    title_face = fitted_font(draw, title, available, 24, True)
    subtitle_face = fitted_font(draw, subtitle, available, 16)
    draw.text((rect[0] + 22, rect[1] + 16), title, font=title_face, fill=TEXT)
    draw.text((rect[0] + 22, rect[1] + 51), subtitle, font=subtitle_face, fill=MUTED)


def card(
    draw: ImageDraw.ImageDraw,
    rect: tuple[int, int, int, int],
    title: str,
    body: list[str],
    accent: str = BLUE,
    dark: bool = False,
) -> None:
    """Draw one component card."""
    fill = "#1B2745" if dark else CARD
    title_color = TEXT if dark else INK
    body_color = MUTED if dark else "#4A5872"
    draw.rounded_rectangle(rect, radius=14, fill=fill, outline=accent, width=2)
    available = rect[2] - rect[0] - 20
    title_face = fitted_font(draw, title, available, 21, True)
    lines = [(title, title_face, title_color)]
    lines.extend(
        (line, fitted_font(draw, line, available, 18), body_color) for line in body
    )
    centered(draw, rect, lines)


def arrow(
    draw: ImageDraw.ImageDraw,
    points: list[tuple[int, int]],
    color: str = BLUE,
    width: int = 4,
    dashed: bool = False,
) -> None:
    """Draw an orthogonal arrow, optionally dashed for credential flow."""
    if dashed:
        for start, end in zip(points, points[1:], strict=False):
            x1, y1 = start
            x2, y2 = end
            length = max(abs(x2 - x1), abs(y2 - y1))
            for offset in range(0, length, 18):
                stop = min(offset + 10, length)
                if x1 == x2:
                    sign = 1 if y2 > y1 else -1
                    draw.line(
                        (x1, y1 + sign * offset, x1, y1 + sign * stop),
                        fill=color,
                        width=width,
                    )
                else:
                    sign = 1 if x2 > x1 else -1
                    draw.line(
                        (x1 + sign * offset, y1, x1 + sign * stop, y1),
                        fill=color,
                        width=width,
                    )
    else:
        draw.line(points, fill=color, width=width, joint="curve")
    x1, y1 = points[-2]
    x2, y2 = points[-1]
    size = 11
    if x2 > x1:
        head = [(x2, y2), (x2 - size, y2 - 7), (x2 - size, y2 + 7)]
    elif x2 < x1:
        head = [(x2, y2), (x2 + size, y2 - 7), (x2 + size, y2 + 7)]
    elif y2 > y1:
        head = [(x2, y2), (x2 - 7, y2 - size), (x2 + 7, y2 - size)]
    else:
        head = [(x2, y2), (x2 - 7, y2 + size), (x2 + 7, y2 + size)]
    draw.polygon(head, fill=color)


def label(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    color: str = MUTED,
) -> None:
    """Draw a compact connector label."""
    draw.text(xy, text, font=F_TINY, fill=color)


def main() -> None:
    """Generate and save the architecture PNG."""
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)

    draw.text(
        (48, 30),
        "JOBSEARCH — Human-in-the-Loop Agentic Application",
        font=F_TITLE,
        fill=TEXT,
    )
    draw.text(
        (50, 86),
        "Private Cloud Run  ·  Explicit execution controls  ·  "
        "Sequential CrewAI  ·  Draft-only outputs",
        font=F_SUBTITLE,
        fill=BLUE,
    )
    draw.rounded_rectangle(
        (1390, 24, 1752, 116), radius=18, fill="#241C46", outline=PURPLE, width=3
    )
    centered(
        draw,
        (1390, 24, 1752, 116),
        [
            ("DEPLOYED & VERIFIED", F_CARD_TITLE, TEXT),
            ("IAP-private · revision 00014-tqp", F_SMALL, MUTED),
        ],
    )

    panel(
        draw,
        (42, 160, 285, 462),
        "HUMAN AUTHORITY",
        "Explicit operator actions",
        PURPLE,
    )
    card(
        draw,
        (65, 242, 262, 354),
        "Authorized operator",
        ["Google account", "Owner-granted access"],
        PURPLE,
        True,
    )
    centered(
        draw,
        (58, 365, 270, 448),
        [
            ("Search jobs", F_SMALL, TEXT),
            ("Select vacancy + Generate", F_SMALL, TEXT),
            ("Review before any use", F_SMALL, TEXT),
        ],
    )

    panel(
        draw,
        (320, 160, 575, 462),
        "GOOGLE CLOUD IAP",
        "Authentication boundary",
        PURPLE,
    )
    card(
        draw,
        (343, 242, 552, 354),
        "Identity-Aware Proxy",
        ["Authorized identities only", "No anonymous access"],
        PURPLE,
        True,
    )
    centered(
        draw,
        (337, 368, 558, 442),
        [
            ("Unauthenticated request", F_SMALL, MUTED),
            ("→ Google sign-in", F_BODY, TEXT),
        ],
    )

    arrow(draw, [(285, 298), (320, 298)], PURPLE)
    arrow(draw, [(575, 298), (615, 298)], PURPLE)

    panel(
        draw,
        (615, 145, 1368, 968),
        "CLOUD RUN · DOCKER DEPLOYMENT BOUNDARY",
        "Non-root container · locked dependencies · private Artifact Registry",
        BLUE,
    )
    card(
        draw,
        (646, 224, 1337, 326),
        "Streamlit presentation layer",
        [
            "Inputs, vacancy selection, draft display and downloads",
            "Business logic remains in owning modules",
        ],
        BLUE,
        True,
    )

    card(
        draw,
        (646, 357, 962, 486),
        "Deterministic demo · default",
        ["Synthetic jobs and drafts", "No credentials or provider calls"],
        TEAL,
        True,
    )
    card(
        draw,
        (1021, 357, 1337, 486),
        "Live · explicit opt-in",
        ["Search and Generate buttons", "Environment credentials required"],
        AMBER,
        True,
    )
    arrow(draw, [(804, 326), (804, 357)], TEAL)
    arrow(draw, [(1179, 326), (1179, 357)], AMBER)

    card(
        draw,
        (646, 527, 1337, 614),
        "Human-selected vacancy + candidate facts",
        [
            "Resume grounds Resume/Cover Letter · bio grounds Messaging",
            "USAJOBS and generated content remain untrusted data",
        ],
        PURPLE,
        True,
    )
    arrow(draw, [(1179, 486), (1179, 527)], AMBER)
    label(draw, (1192, 495), "selected announcement", AMBER)

    panel(
        draw,
        (646, 648, 1337, 868),
        "CREWAI ORCHESTRATOR",
        "Process.sequential · explicit task dependencies · validated handoffs",
        TEAL,
    )
    card(
        draw,
        (670, 730, 866, 831),
        "1 · JD Analyst",
        ["Structured vacancy", "analysis"],
        TEAL,
    )
    card(
        draw,
        (892, 730, 1088, 831),
        "2 · Resume + CL",
        ["Grounded summary", "+ cover letter"],
        TEAL,
    )
    card(
        draw,
        (1114, 730, 1313, 831),
        "3 · Messaging",
        ["Outreach draft", "under 150 words"],
        TEAL,
    )
    arrow(draw, [(866, 781), (892, 781)], TEAL)
    arrow(draw, [(1088, 781), (1114, 781)], TEAL)
    arrow(draw, [(991, 614), (991, 648)], AMBER)
    label(draw, (1004, 619), "Live generation", AMBER)

    panel(
        draw,
        (1410, 160, 1758, 968),
        "EXTERNAL BOUNDARIES",
        "No visitor-supplied credentials",
        AMBER,
    )
    card(
        draw,
        (1434, 357, 1734, 486),
        "USAJOBS Search API",
        ["Live vacancy retrieval only", "Up to five validated results"],
        AMBER,
        True,
    )
    card(
        draw,
        (1434, 648, 1734, 790),
        "Gemini provider",
        ["Live text generation only", "60s timeout · ≤3 attempts/call"],
        AMBER,
        True,
    )
    card(
        draw,
        (1434, 827, 1734, 944),
        "Secret Manager",
        ["Version-1 secret references", "Credentials provisioned at deploy"],
        AMBER,
        True,
    )

    arrow(draw, [(1337, 407), (1434, 407)], AMBER)
    label(draw, (1420, 336), "Search jobs", AMBER)
    arrow(draw, [(1434, 461), (1392, 461), (1392, 570), (1337, 570)], AMBER)
    label(draw, (1420, 487), "vacancies", AMBER)
    arrow(draw, [(1337, 719), (1434, 719)], AMBER)
    label(draw, (1420, 627), "Live text", AMBER)
    arrow(draw, [(1700, 827), (1700, 799), (1368, 799)], AMBER, dashed=True)
    label(draw, (1420, 806), "credential flow · no secret values", AMBER)

    card(
        draw,
        (42, 1050, 380, 1178),
        "Four draft materials",
        ["JD analysis · resume summary", "cover letter · outreach draft"],
        TEAL,
        True,
    )
    card(
        draw,
        (410, 1050, 778, 1178),
        "Human review before use",
        ["No submission · no message transmission", "No automated employer contact"],
        PURPLE,
        True,
    )
    card(
        draw,
        (808, 1050, 1155, 1178),
        "Reviewer downloads",
        ["Four individual text files", "+ one combined in-memory ZIP"],
        BLUE,
        True,
    )
    card(
        draw,
        (1185, 1050, 1758, 1178),
        "Session-isolated temporary preparation outputs",
        [
            "report.md · resume output · cover-letter artifact · CSV record",
            "Automatic after success · ephemeral · no raw resume or bio",
        ],
        TEAL,
        True,
    )

    arrow(draw, [(804, 486), (630, 486), (630, 980), (211, 980), (211, 1050)], TEAL)
    label(draw, (70, 940), "Deterministic drafts · bypass CrewAI and providers", TEAL)
    arrow(draw, [(991, 868), (991, 1030), (300, 1030), (300, 1050)], BLUE)
    label(draw, (640, 995), "Validated live drafts", BLUE)
    arrow(draw, [(380, 1114), (410, 1114)], PURPLE)
    arrow(draw, [(778, 1114), (808, 1114)], BLUE)
    arrow(draw, [(1200, 868), (1200, 1000), (1470, 1000), (1470, 1050)], TEAL)
    label(draw, (1215, 972), "Automatic after successful generation", TEAL)

    draw.line((50, 1210, 93, 1210), fill=BLUE, width=4)
    draw.polygon([(93, 1210), (83, 1204), (83, 1216)], fill=BLUE)
    draw.text((104, 1199), "Data / execution", font=F_SMALL, fill=MUTED)
    draw.line((280, 1210, 323, 1210), fill=PURPLE, width=4)
    draw.text((335, 1199), "Human authority", font=F_SMALL, fill=MUTED)
    for x in range(515, 558, 18):
        draw.line((x, 1210, min(x + 10, 558), 1210), fill=AMBER, width=4)
    draw.text((570, 1199), "Credential provisioning", font=F_SMALL, fill=MUTED)
    draw.rounded_rectangle((790, 1194, 814, 1218), radius=5, outline=BLUE, width=3)
    draw.text((826, 1199), "Deployment boundary", font=F_SMALL, fill=MUTED)
    draw.text(
        (1080, 1199),
        "Demo makes no USAJOBS or Gemini request",
        font=F_SMALL,
        fill=TEAL,
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    image.save(OUTPUT, format="PNG", optimize=True)
    print(f"Wrote {OUTPUT} ({WIDTH}x{HEIGHT})")


if __name__ == "__main__":
    main()
