"""The PDF report.

Modelled on a credit report rather than a brochure: a masthead, a single
headline score with its band, a table of every sub-score, then the evidence
that produced them, and finally the limits of the analysis. Charts are drawn
from the same numbers the dashboard uses, so print and screen never disagree.
"""

from __future__ import annotations

import io
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import qrcode  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_JUSTIFY  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402
from reportlab.platypus import (  # noqa: E402
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from app.core.schemas import AnalysisReport, Availability, Band, Direction

INK = colors.HexColor("#101A1E")
MUTED = colors.HexColor("#5B6B72")
RULE = colors.HexColor("#D6DEE1")
HYDRO = colors.HexColor("#1E6E8C")
PAPER = colors.HexColor("#FFFFFF")

BAND_HEX = {
    Band.LOW: "#2F7D5D",
    Band.MODERATE: "#6C8F3E",
    Band.ELEVATED: "#B98218",
    Band.HIGH: "#C4551F",
    Band.SEVERE: "#8E2B21",
}
BAND_COLOURS = {band: colors.HexColor(hexcode) for band, hexcode in BAND_HEX.items()}


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "title", parent=base["Title"], fontName="Times-Bold", fontSize=26,
            leading=30, textColor=INK, alignment=0, spaceAfter=2,
        ),
        "eyebrow": ParagraphStyle(
            "eyebrow", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=7.5,
            leading=10, textColor=HYDRO, spaceAfter=6,
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Heading2"], fontName="Times-Bold", fontSize=13.5,
            leading=17, textColor=INK, spaceBefore=14, spaceAfter=5,
        ),
        "body": ParagraphStyle(
            "body", parent=base["BodyText"], fontName="Helvetica", fontSize=9.4,
            leading=14.2, textColor=INK, alignment=TA_JUSTIFY, spaceAfter=7,
        ),
        "small": ParagraphStyle(
            "small", parent=base["BodyText"], fontName="Helvetica", fontSize=7.8,
            leading=11, textColor=MUTED, spaceAfter=4,
        ),
        "score": ParagraphStyle(
            "score", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=52,
            leading=54, textColor=INK,
        ),
        "cell": ParagraphStyle(
            "cell", parent=base["Normal"], fontName="Helvetica", fontSize=8.2, leading=11.4,
            textColor=INK,
        ),
    }


def _chart(draw, width_mm: float, height_mm: float) -> Image | None:
    figure, axis = plt.subplots(figsize=(width_mm / 25.4, height_mm / 25.4), dpi=200)
    try:
        drew = draw(axis)
        if drew is False:
            plt.close(figure)
            return None
        for spine in ("top", "right"):
            axis.spines[spine].set_visible(False)
        for spine in ("left", "bottom"):
            axis.spines[spine].set_color("#C7D1D5")
        axis.tick_params(colors="#5B6B72", labelsize=7)
        axis.grid(axis="y", color="#E6ECEE", linewidth=0.7)
        axis.set_axisbelow(True)
        buffer = io.BytesIO()
        figure.tight_layout(pad=0.4)
        figure.savefig(buffer, format="png", transparent=True)
        plt.close(figure)
        buffer.seek(0)
        return Image(buffer, width=width_mm * mm, height=height_mm * mm)
    except Exception:  # noqa: BLE001 - a chart must never break the document
        plt.close(figure)
        return None


def _cross_section_chart(report: AnalysisReport) -> Image | None:
    profile = report.features.terrain.cross_section
    if len(profile) < 5:
        return None

    def draw(axis) -> bool:
        xs = [p["distance_m"] for p in profile]
        ys = [p["elevation_m"] for p in profile]
        centre = ys[len(ys) // 2]
        axis.plot(xs, ys, color="#101A1E", linewidth=1.4)
        axis.fill_between(xs, ys, min(ys) - 0.5, color="#E4EBED")
        axis.axhline(centre, color="#1E6E8C", linewidth=0.9, linestyle=(0, (4, 3)))
        axis.scatter([0], [centre], color="#C4551F", zorder=5, s=22)
        axis.set_xlabel("metres along the downhill axis", fontsize=7)
        axis.set_ylabel("elevation (m)", fontsize=7)
        return True

    return _chart(draw, 165, 52)


def _rainfall_chart(report: AnalysisReport) -> Image | None:
    series = report.features.rainfall.annual_series
    if len(series) < 5:
        return None

    def draw(axis) -> bool:
        years = [int(row["year"]) for row in series]
        totals = [row["total_mm"] for row in series]
        axis.bar(years, totals, color="#9FBAC4", width=0.72)
        mean = sum(totals) / len(totals)
        axis.axhline(mean, color="#1E6E8C", linewidth=1.0)
        axis.set_ylabel("annual rainfall (mm)", fontsize=7)
        return True

    return _chart(draw, 165, 48)


def _satellite_chart(report: AnalysisReport) -> Image | None:
    observations = report.features.satellite.observations
    if len(observations) < 3:
        return None

    def draw(axis) -> bool:
        years = [o.year for o in observations]
        values = [o.water_frequency * 100 for o in observations]
        axis.plot(years, values, color="#1E6E8C", linewidth=1.6, marker="o", markersize=3.5)
        axis.fill_between(years, values, 0, color="#DCE8EC")
        axis.set_ylabel("share of clear scenes with water (%)", fontsize=7)
        return True

    return _chart(draw, 165, 46)


def _qr(report: AnalysisReport) -> Image | None:
    if not report.verification_url:
        return None
    code = qrcode.QRCode(box_size=4, border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    code.add_data(report.verification_url)
    code.make(fit=True)
    image = code.make_image(fill_color="#101A1E", back_color="white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    return Image(buffer, width=22 * mm, height=22 * mm)


def _header_footer(report: AnalysisReport):
    def render(canvas, doc):
        canvas.saveState()
        width, height = A4
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(HYDRO)
        canvas.drawString(18 * mm, height - 12 * mm, "FLOODFAX AI")
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawRightString(
            width - 18 * mm, height - 12 * mm, f"Property risk report · {report.id}"
        )
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.6)
        canvas.line(18 * mm, height - 14.5 * mm, width - 18 * mm, height - 14.5 * mm)
        canvas.line(18 * mm, 14 * mm, width - 18 * mm, 14 * mm)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(
            18 * mm,
            10 * mm,
            "Environmental risk assessment. Not a survey, valuation, or insurance quotation.",
        )
        canvas.drawRightString(width - 18 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    return render


def _score_block(report: AnalysisReport, styles) -> Table:
    flood = report.flood_risk
    colour = BAND_HEX[flood.band]
    left = [
        Paragraph("FLOOD RISK SCORE", styles["eyebrow"]),
        Paragraph(f'<font color="{colour}">{flood.score:.0f}</font>', styles["score"]),
        Paragraph(
            f"<b>{flood.band.value.upper()}</b> · 0 is safest, 100 is severe", styles["small"]
        ),
        Paragraph(flood.headline + ".", styles["body"]),
    ]
    right_rows = [
        ["Overall investment standing", f"{report.investment_score.score:.0f} / 100"],
        ["Confidence in this assessment", f"{report.confidence:.0%}"],
        ["Analysis written by", "AI narrative" if report.narrative.generated_by == "openai" else "Rule-based composer"],
        ["Report issued", report.created_at.strftime("%d %B %Y, %H:%M UTC")],
    ]
    right = Table(right_rows, colWidths=[52 * mm, 32 * mm])
    right.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica"),
                ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.4),
                ("TEXTCOLOR", (0, 0), (0, -1), MUTED),
                ("TEXTCOLOR", (1, 0), (1, -1), INK),
                ("LINEBELOW", (0, 0), (-1, -2), 0.4, RULE),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ]
        )
    )
    block = Table([[left, right]], colWidths=[86 * mm, 88 * mm])
    block.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (0, 0), 0),
                ("RIGHTPADDING", (1, 0), (1, 0), 0),
            ]
        )
    )
    return block


def _metrics_table(report: AnalysisReport, styles) -> Table:
    header = ["Factor", "Score", "Band", "What it means"]
    rows = [header]
    styling = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F2F5F6")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.2),
        ("TEXTCOLOR", (0, 0), (-1, 0), MUTED),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]
    for index, metric in enumerate(report.metrics, start=1):
        direction = "lower is better" if metric.direction is Direction.LOWER_IS_BETTER else "higher is better"
        rows.append(
            [
                Paragraph(f"<b>{metric.label}</b><br/><font size=6.6 color='#5B6B72'>{direction}</font>", styles["cell"]),
                Paragraph(f"<b>{metric.score:.0f}</b>", styles["cell"]),
                Paragraph(metric.band.value.title(), styles["cell"]),
                Paragraph(metric.headline + ".", styles["cell"]),
            ]
        )
        styling.append(("TEXTCOLOR", (2, index), (2, index), BAND_COLOURS[metric.band]))
        if metric.availability is not Availability.OK:
            styling.append(("TEXTCOLOR", (0, index), (1, index), MUTED))

    table = Table(rows, colWidths=[42 * mm, 14 * mm, 22 * mm, 96 * mm], repeatRows=1)
    table.setStyle(TableStyle(styling))
    return table


def _section(title: str, body: str, styles) -> list:
    return [Paragraph(title, styles["h2"]), Paragraph(body, styles["body"])]


def render_report_pdf(report: AnalysisReport) -> bytes:
    styles = _styles()
    buffer = io.BytesIO()
    document = BaseDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=20 * mm,
        bottomMargin=18 * mm,
        title=f"FloodFax report — {report.location.label}",
        author="FloodFax AI",
        subject="Property flood and environmental risk assessment",
    )
    frame = Frame(
        document.leftMargin,
        document.bottomMargin,
        document.width,
        document.height,
        id="body",
    )
    document.addPageTemplates(
        [PageTemplate(id="main", frames=[frame], onPage=_header_footer(report))]
    )

    location = report.location
    story: list = [
        Paragraph("PROPERTY RISK REPORT", styles["eyebrow"]),
        Paragraph(location.label, styles["title"]),
        Paragraph(
            f"{location.address or 'Address unavailable'} · "
            f"{location.coordinates.lat:.5f}, {location.coordinates.lng:.5f}",
            styles["small"],
        ),
        Spacer(1, 8),
        _score_block(report, styles),
        Spacer(1, 6),
    ]

    story += _section("Executive summary", report.narrative.executive_summary, styles)
    story += [Paragraph("Risk factors", styles["h2"]), _metrics_table(report, styles)]

    story.append(PageBreak())
    story += _section("Flood intelligence", report.narrative.flood_intelligence, styles)

    cross_section = _cross_section_chart(report)
    if cross_section:
        terrain = report.features.terrain
        story += [
            KeepTogether(
                [
                    Paragraph("Terrain cross-section through the parcel", styles["h2"]),
                    cross_section,
                    Paragraph(
                        f"Ground profile along the steepest-descent axis, falling "
                        f"{terrain.drainage_bearing} at {terrain.slope_percent:.1f}%. "
                        f"The marker is the parcel; the dashed line is its level. "
                        f"Sampled from {terrain.dataset} at {terrain.grid_spacing_m:.0f} m spacing.",
                        styles["small"],
                    ),
                ]
            )
        ]

    story += _section("Elevation and drainage", report.narrative.terrain_and_drainage, styles)

    rainfall = _rainfall_chart(report)
    if rainfall:
        rain = report.features.rainfall
        story += [
            KeepTogether(
                [
                    Paragraph("Annual rainfall on record", styles["h2"]),
                    rainfall,
                    Paragraph(
                        f"Annual totals {rain.first_year}–{rain.last_year} against the "
                        f"{rain.mean_annual_mm:.0f} mm mean. ERA5 reanalysis via Open-Meteo.",
                        styles["small"],
                    ),
                ]
            )
        ]

    story += _section("Climate outlook", report.narrative.climate_outlook, styles)

    satellite = _satellite_chart(report)
    if satellite:
        story += [
            KeepTogether(
                [
                    Paragraph("Satellite surface-water timeline", styles["h2"]),
                    satellite,
                    Paragraph(
                        f"{report.features.satellite.index} water detection over the parcel "
                        f"neighbourhood. {report.features.satellite.detail}",
                        styles["small"],
                    ),
                ]
            )
        ]

    story += _section("Infrastructure and access", report.narrative.infrastructure, styles)

    story.append(PageBreak())
    story.append(Paragraph("Recommendations", styles["h2"]))
    for recommendation in report.recommendations:
        story.append(
            Paragraph(
                f"<b>{recommendation.title}</b> "
                f"<font size=6.8 color='#5B6B72'>{recommendation.priority.upper()}</font><br/>"
                f"{recommendation.detail}<br/>"
                f"<font size=7.4 color='#5B6B72'>Triggered by: {recommendation.rationale}</font>",
                styles["body"],
            )
        )

    story.append(Paragraph("Confidence and limits", styles["h2"]))
    story.append(Paragraph(report.confidence_note, styles["body"]))
    for caveat in report.narrative.caveats:
        story.append(Paragraph(f"— {caveat}", styles["small"]))

    story.append(Paragraph("Data sources", styles["h2"]))
    source_rows = [["Dataset", "Provider", "Status", "Licence"]]
    for source in report.sources:
        source_rows.append(
            [
                Paragraph(source.name, styles["cell"]),
                Paragraph(source.provider, styles["cell"]),
                Paragraph(source.availability.value, styles["cell"]),
                Paragraph(source.licence or "—", styles["cell"]),
            ]
        )
    sources_table = Table(source_rows, colWidths=[58 * mm, 46 * mm, 22 * mm, 48 * mm], repeatRows=1)
    sources_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F2F5F6")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.6),
                ("TEXTCOLOR", (0, 0), (-1, 0), MUTED),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(sources_table)

    qr = _qr(report)
    verification = [
        Paragraph("Verification", styles["h2"]),
        Paragraph(
            f"Report {report.id} was generated on "
            f"{report.created_at.strftime('%d %B %Y at %H:%M UTC')}. Scan to open the live "
            f"dashboard, where every figure above is re-derivable from its source dataset."
            + (f"<br/>{report.verification_url}" if report.verification_url else ""),
            styles["small"],
        ),
    ]
    if qr:
        block = Table([[qr, verification]], colWidths=[26 * mm, 148 * mm])
        block.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (0, 0), 0)]))
        story.append(block)
    else:
        story += verification

    document.build(story)
    buffer.seek(0)
    return buffer.read()


def report_filename(report: AnalysisReport) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in report.location.label.lower())
    slug = "-".join(part for part in slug.split("-") if part)[:48] or "property"
    stamp = datetime.now().strftime("%Y%m%d")
    return f"floodfax-{slug}-{stamp}.pdf"
