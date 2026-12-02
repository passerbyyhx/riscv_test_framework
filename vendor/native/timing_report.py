"""Render the concise portrait PDF summary for an ACT4 timing run."""

from collections import Counter, defaultdict
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


MARGIN = 44
PAGE_WIDTH, PAGE_HEIGHT = A4
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN - 12  # Includes the document frame's horizontal padding.
INK = colors.HexColor("#142D43")
MUTED = colors.HexColor("#486078")
ACCENT = colors.HexColor("#126E73")
RULE = colors.HexColor("#CFDAE3")
STRIPE = colors.HexColor("#F1F5F8")
TITLE = ParagraphStyle("Title", fontName="Helvetica-Bold", fontSize=26, leading=31,
                       textColor=INK, spaceAfter=9)
HEADING = ParagraphStyle("Heading", fontName="Helvetica-Bold", fontSize=13, leading=16,
                         textColor=INK, spaceBefore=16, spaceAfter=6, keepWithNext=True)
BODY = ParagraphStyle("Body", fontName="Helvetica", fontSize=9.5, leading=14,
                      textColor=INK, spaceAfter=6)
NOTE = ParagraphStyle("Note", parent=BODY, textColor=MUTED)
CELL = ParagraphStyle("Cell", parent=BODY, fontSize=8.5, leading=11, spaceAfter=0)
NUMERIC = ParagraphStyle("Numeric", parent=CELL, alignment=TA_RIGHT)
COLUMN = ParagraphStyle("Column", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
COLUMN_NUMBER = ParagraphStyle("ColumnNumber", parent=COLUMN, alignment=TA_RIGHT)


def _text(value):
    if value is None or value == "":
        return "N/A"
    return str(value).encode("cp1252", errors="backslashreplace").decode("cp1252")


def _number(value, decimals=None):
    if value is None:
        return "N/A"
    if decimals is None:
        return f"{value:,}"
    return f"{value:,.{decimals}f}"


def _seconds(value):
    return "N/A" if value is None else f"{_number(value, 3)} s"


def _paragraph(value, style=BODY):
    return Paragraph(escape(_text(value)), style)


def _fact(label, value, style=BODY):
    return Paragraph(f"<b>{escape(label)}</b>  {escape(_text(value))}", style)


def _board_title(label):
    return {
        "xiao": "XIAO ESP32-C6",
        "waveshare": "Waveshare ESP32-C6-LCD",
    }.get(str(label).casefold(), _text(label))


def _actual_repeats(counts):
    if not counts:
        return "N/A"
    low, high = min(counts), max(counts)
    return _number(low) if low == high else f"{_number(low)} to {_number(high)}"


def _table(headers, rows, widths, *, number_columns):
    columns = [_paragraph(value, COLUMN_NUMBER if i in number_columns else COLUMN)
               for i, value in enumerate(headers)]
    body = [[value if isinstance(value, Paragraph) else
             _paragraph(value, NUMERIC if i in number_columns else CELL)
             for i, value in enumerate(row)] for row in rows]
    table = Table([columns, *body], colWidths=[CONTENT_WIDTH * w / sum(widths) for w in widths],
                  repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [STRIPE, colors.white]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return table


def write_timing_pdf(path, summary, case_rows):
    """Write run counts and host wall times. Per-case statistics belong in HTML."""
    timing = summary.get("timing") or {}
    manifest = summary.get("manifest") or {}
    boards = summary.get("boards") or []
    cases_by_board = defaultdict(Counter)
    repeats_by_board = defaultdict(Counter)
    all_repeats = Counter()
    for row in case_rows:
        label = row.get("board")
        cases_by_board[label][row.get("status")] += 1
        samples = row.get("timing_samples")
        if isinstance(samples, int) and samples > 0:
            repeats_by_board[label][samples] += 1
            all_repeats[samples] += 1

    retained = sum(counts.total() for counts in cases_by_board.values())
    timed = all_repeats.total()
    total_samples = sum(n * count for n, count in all_repeats.items())
    story = [Paragraph("RV32I timing summary", TITLE)]
    if summary.get("source_run_id"):
        story.append(_fact("Regenerated summary for source run", summary["source_run_id"], NOTE))
    story.extend([
        _fact("Run status", f"{_text(summary.get('status'))}  |  Runner {_text(summary.get('runner_version'))}"),
        _fact("Start and finish (UTC)", f"{_text(summary.get('started_utc'))} to {_text(summary.get('finished_utc'))}"),
        _fact("Planned scope", f"{len(boards):,} boards, {len(manifest.get('groups') or []):,} instruction groups,"
              f" {_number(manifest.get('total_vectors_per_board'))} cases per board."),
        _fact("Requested repeats per case", _number(timing.get("repeats"))),
        _fact("Actual repeats per timed case", _actual_repeats(all_repeats)),
        _fact("Case timing coverage", f"{timed:,} timed / {retained:,} retained cases."
              f" {total_samples:,} total case samples."),
    ])
    if manifest.get("source_commit"):
        story.append(_fact("Upstream test revision", manifest["source_commit"], NOTE))
    if summary.get("error"):
        story.append(_fact("Run error", summary["error"]))

    if boards:
        story.append(Paragraph("Board results", HEADING))
        coverage_rows = []
        duration_rows = []
        board_errors = []
        for board in boards:
            label = board.get("board")
            title = _board_title(label)
            port = board.get("active_port") or board.get("requested_port")
            clock = board.get("timing_cpu_hz")
            description = f"{_text(port)} / {_number(clock)} Hz" if clock else _text(port)
            board_cell = Paragraph(f"<b>{escape(title)}</b><br/>{escape(description)}", CELL)
            groups = board.get("groups") or []
            completed_groups = sum(group.get("status") in {"PASS", "FAIL"} for group in groups)
            counts = cases_by_board[label]
            actual_repeats = repeats_by_board[label]
            coverage_rows.append([
                board_cell, _text(board.get("status")), f"{completed_groups:,}/{len(groups):,}",
                _number(counts["PASS"]), _number(counts["FAIL"]), _number(counts.total()),
                _actual_repeats(actual_repeats), _number(sum(n * count for n, count in actual_repeats.items())),
            ])
            elapsed = board.get("timing_host_seconds") or {}
            duration_rows.append([title, *(_number(elapsed.get(key), 3) for key in (
                "probe", "flash", "reconnect_after_flash", "handshake", "replay", "total",
            ))])
            if board.get("error"):
                board_errors.append(_fact(f"{title} error", board["error"]))
        story.append(_table(
            ["Board / clock", "Status", "Groups", "Passed", "Failed", "Retained", "Actual N", "Case samples"],
            coverage_rows, [134, 55, 43, 45, 42, 50, 57, 75],
            number_columns={2, 3, 4, 5, 6, 7},
        ))
        story.extend([
            Spacer(1, 5),
            _paragraph("Groups lists completed / planned counts. Actual N counts observations for each timed case.", NOTE),
            *board_errors,
        ])

    story.extend([
        Paragraph("Host wall time", HEADING),
        _fact("Run elapsed", _seconds(timing.get("host_elapsed_seconds"))),
        _paragraph("Elapsed time stops before final output generation. Board and group phases are included in the run elapsed time.", NOTE),
    ])
    phases = [f"{name.replace('_', ' ').capitalize()} {_seconds(value)}"
              for name, value in (timing.get("host_phases_seconds") or {}).items()]
    for start in range(0, len(phases), 3):
        story.append(_paragraph("  |  ".join(phases[start:start + 3])))
    if boards:
        story.append(_table(
            ["Board", "Probe (s)", "Flash (s)", "Reconnect (s)", "Handshake (s)", "Replay (s)", "Total (s)"],
            duration_rows, [142, 53, 53, 65, 66, 55, 67],
            number_columns={1, 2, 3, 4, 5, 6},
        ))
    story.extend([
        Paragraph("Timing method", HEADING),
        _paragraph(
            "Each case sample is the board cycle-counter delta around one native instruction."
            " The interval includes the measurement floor and instruction-fetch effects."
            " See timing_report.html for the mean and sample standard deviation of repeated observations"
            " of each individual case. Sample standard deviation requires at least two observations.", NOTE,
        ),
    ])

    def page_frame(canvas, doc):
        masthead = "SYNTHETIC DEMO / NO BOARD MEASUREMENTS" if summary.get("synthetic") else "ACT4-DERIVED RV32I / ESP32-C6"
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(ACCENT)
        canvas.drawString(MARGIN, PAGE_HEIGHT - 33, masthead)
        canvas.setStrokeColor(RULE)
        canvas.line(MARGIN, PAGE_HEIGHT - 41, PAGE_WIDTH - MARGIN, PAGE_HEIGHT - 41)
        canvas.line(MARGIN, 37, PAGE_WIDTH - MARGIN, 37)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(MARGIN, 25, "ACT4 timing summary")
        canvas.drawRightString(PAGE_WIDTH - MARGIN, 25, f"Page {doc.page}")

    doc = SimpleDocTemplate(
        str(path), pagesize=A4, title="ACT4-derived RV32I timing summary",
        leftMargin=MARGIN, rightMargin=MARGIN, topMargin=56, bottomMargin=50,
    )
    doc.build(story, onFirstPage=page_frame, onLaterPages=page_frame)
