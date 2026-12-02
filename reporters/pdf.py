"""Concise portrait summaries; individual observations remain in HTML and JSON."""
from __future__ import annotations

import json
from html import escape
from pathlib import Path


def _short(value, limit: int = 120) -> str:
    text = (json.dumps(value, ensure_ascii=True) if isinstance(value, (dict, list)) else
            f'{value:,.4f}' if isinstance(value, float) else str(value))
    return escape(text[:limit] + ('...' if len(text) > limit else ''))


def render_pdf(result: dict, path: Path) -> None:
    import reportlab
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

    document = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
                                 topMargin=18*mm, bottomMargin=18*mm,
                                 title='RISC-V Verification Run Summary', author='RISC-V Verification Framework')
    font_dir = Path(reportlab.__file__).resolve().parent / 'fonts'
    for name, filename in [('RunRegular', 'Vera.ttf'), ('RunBold', 'VeraBd.ttf')]:
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(font_dir / filename)))
    styles = getSampleStyleSheet()
    for name in ('Title', 'Heading2'):
        styles[name].fontName = 'RunBold'
    styles.add(ParagraphStyle(name='RunBody', fontName='RunRegular', fontSize=9, leading=13,
                             textColor=colors.HexColor('#263f50'), spaceAfter=7))
    styles.add(ParagraphStyle(name='RunSmall', fontName='RunRegular', fontSize=8, leading=11,
                             textColor=colors.HexColor('#536a7a'), spaceAfter=5))
    body = styles['RunBody']
    small = styles['RunSmall']
    story = [Paragraph('RISC-V Verification', styles['Title']),
             Paragraph('Run summary', styles['Heading2']),
             Paragraph('Run: ' + _short(result.get('run_id', 'Unknown')), body)]
    target = result.get('target', {})
    target_id = target.get('id', 'Unspecified') if isinstance(target, dict) else target
    basics = [('Status', result.get('status', 'UNKNOWN')), ('Target', target_id),
              ('Provider', result.get('provider', 'Unspecified')),
              ('Framework / result schema', f"{result.get('framework_version', 'Unspecified')} / {result.get('schema_version', 'Unspecified')}"),
              ('Recorded observations', len(result.get('cases', []))),
              ('Execution before reports (s)', result.get('execution_elapsed_s', 'Not recorded'))]
    if 'end_to_end_elapsed_s' in result:
        basics.append(('Original run through reports (s)', result['end_to_end_elapsed_s']))

    def add_table(rows, compact=False):
        cell_style = small if compact else body
        cells = [[Paragraph(_short(str(k).replace('_', ' '), 60), cell_style), Paragraph(_short(v, 100), cell_style)] for k, v in rows]
        if compact:
            cells = [cells[i] + (cells[i + 1] if i + 1 < len(cells) else ['', '']) for i in range(0, len(cells), 2)]
        widths = [45*mm, 42*mm, 45*mm, 42*mm] if compact else [65*mm, 109*mm]
        table = Table(cells, colWidths=widths, hAlign='LEFT')
        table.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                   ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#edf3f7')),
                                   ('LINEBELOW', (0, 0), (-1, -1), .4, colors.HexColor('#d7e1e9')),
                                   ('TOPPADDING', (0, 0), (-1, -1), 6),
                                   ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]))
        story.append(table)
        story.append(Spacer(1, 5*mm))

    add_table(basics)
    counts = result.get('counts', {})
    if isinstance(counts, dict) and counts:
        story.append(Paragraph('Test accounting', styles['Heading2']))
        add_table(list(counts.items())[:12], compact=True)
        if len(counts) > 12:
            story.append(Paragraph('Additional accounting fields are available in the HTML and JSON reports.', small))
    phases = result.get('phase_durations') or result.get('details', {}).get('phase_durations', {})
    if isinstance(phases, dict) and phases:
        story.append(Paragraph('Phase durations (seconds)', styles['Heading2']))
        add_table(list(phases.items())[:8], compact=True)
    story.append(Paragraph('Measurement scope', styles['Heading2']))
    story.append(Paragraph('Timing statistics belong to one case, target, attempt and measurement policy. '
                           'No means or standard deviations are pooled across different cases. '
                           'Sample SD uses N - 1 and is unavailable for fewer than two samples. '
                           'Requested and received sample counts are retained in each observation.', body))
    story.append(Paragraph('Execution duration starts after planning and lock acquisition and ends before reporting. '
                           'The original run duration through initial report generation is retained in report.json; '
                           'it excludes final result persistence. Regenerated reports can display that duration. Native legacy '
                           'elapsed time, when present, ends before report generation and remains a separate metric. '
                           'Hardware counter intervals are not interchangeable with simulated cycles or instruction counts.', small))
    story.append(Paragraph('Use report.html for case search, filters and Detail views. Use report.json, report.csv, '
                           'junit.xml and the retained raw artifacts for complete evidence. '
                           'A catalog entry, excluded test or missing backend is never counted as a pass.', small))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont('RunRegular', 8)
        canvas.setFillColor(colors.HexColor('#536a7a'))
        canvas.drawString(18*mm, 11*mm, 'RISC-V Verification Framework | Summary only')
        canvas.drawRightString(A4[0]-18*mm, 11*mm, f'Page {doc.page}')
        canvas.restoreState()

    document.build(story, onFirstPage=footer, onLaterPages=footer)
