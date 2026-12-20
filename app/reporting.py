from __future__ import annotations

import io
import re
from datetime import datetime, timezone
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether,
)


def _number(value: Any, digits: int = 2) -> str:
    if value is None:
        return "N/A"
    try:
        return f"{float(value):,.{digits}f}"
    except (TypeError, ValueError):
        return str(value)


def _safe_sheet_title(value: str) -> str:
    return re.sub(r'[\[\]:*?/\\]', '', value)[:31] or "Company"


def _table_data(headers: list[str], rows: list[list[Any]]) -> list[list[Any]]:
    formatted_headers = [
        _number(value, 1) if isinstance(value, float) else str(value)
        for value in headers
    ]
    formatted_rows = []
    for row in rows:
        formatted = []
        for index, value in enumerate(row):
            header = str(headers[index]).strip().lower() if index < len(headers) else ""
            if value is None:
                formatted.append("N/A")
            elif isinstance(value, (int, float)) and header in ("year", "fiscal year"):
                formatted.append(str(int(value)))
            elif isinstance(value, (int, float)):
                formatted.append(_number(value))
            else:
                formatted.append(str(value))
        formatted_rows.append(formatted)
    return [formatted_headers] + formatted_rows


def build_excel_report(result: dict[str, Any]) -> bytes:
    wb = Workbook()
    summary = wb.active
    summary.title = "Executive Summary"

    valuation = result["company_valuation"]
    assumptions = result["assumptions"]
    verdict = result["verdict"]

    summary.append(["FINSIGHT ML | VALUATION REPORT"])
    summary.append(["Company", result["company_name"]])
    summary.append(["Generated (UTC)", datetime.now(timezone.utc).isoformat()])
    summary.append(["Historical period", " - ".join(map(str, result["historical_period"]))])
    summary.append(["Enterprise value", valuation["enterprise_value"]])
    summary.append(["Equity value", valuation["equity_value"]])
    summary.append(["PV explicit cash flows", valuation["pv_explicit_cash_flows"]])
    summary.append(["PV terminal value", valuation["pv_terminal_value"]])
    summary.append(["Terminal value share (%)", valuation["terminal_value_share_pct"]])
    summary.append(["Verdict", verdict["label"]])
    summary.append(["Model confidence", verdict["confidence"]])
    summary.append(["Currency / units", valuation.get("currency_unit", "Same units as uploaded financials")])
    summary.append(["Accounting framework", assumptions.get("accounting_framework", "IFRS")])
    summary.append(["Reporting basis", f"{assumptions.get('reporting_currency', 'USD')} {assumptions.get('financial_units', 'millions')}"])


    history = wb.create_sheet("Historical Financials")
    history.append(["Year", "Revenue", "EBITDA", "Depreciation", "CapEx", "NWC"])
    for row in result["historical_financials"]:
        history.append([
            row["year"], row["revenue"], row["ebitda"],
            row["depreciation"], row["capex"], row["nwc"]
        ])

    hist_profit = wb.create_sheet("Historical Profitability")
    hist_profit.append(["Year", "EBITDA", "EBIT", "NOPAT", "UFCF"])
    for row in result["historical_profitability"]:
        hist_profit.append([
            row["year"], row["ebitda"], row["ebit"],
            row["nopat"], row["ufcf"]
        ])


    # Editable forecast drivers
    drivers = wb.create_sheet("Forecast Drivers")
    drivers.append([
        "Year", "Revenue Growth", "EBITDA Margin",
        "D&A / Revenue", "CapEx / Revenue", "NWC / Revenue"
    ])

    historical_inputs = result["historical_financials"]
    last_history_row = len(historical_inputs) + 1
    previous_revenue = historical_inputs[-1]["revenue"]

    for row in result["forecast"]:
        revenue = float(row["revenue"])
        drivers.append([
            row["year"],
            revenue / previous_revenue - 1 if previous_revenue else 0,
            row["ebitda"] / revenue if revenue else 0,
            row["depreciation"] / revenue if revenue else 0,
            row["capex"] / revenue if revenue else 0,
            row["nwc"] / revenue if revenue else 0,
        ])
        previous_revenue = revenue

    # Formula-driven forecast
    forecast = wb.create_sheet("Forecast")
    forecast.append([
        "Year", "Revenue", "EBITDA", "EBIT", "Depreciation",
        "Cash Taxes", "NOPAT", "CapEx", "NWC",
        "Change in NWC", "UFCF"
    ])

    for index, row in enumerate(result["forecast"], start=2):
        driver = index

        if index == 2:
            revenue_formula = (
                f"='Historical Financials'!B{last_history_row}"
                f"*(1+'Forecast Drivers'!B{driver})"
            )
            nwc_change = (
                f"=I{index}-'Historical Financials'!F{last_history_row}"
            )
        else:
            revenue_formula = (
                f"=B{index-1}*(1+'Forecast Drivers'!B{driver})"
            )
            nwc_change = f"=I{index}-I{index-1}"

        forecast.append([
            row["year"],
            revenue_formula,
            f"=B{index}*'Forecast Drivers'!C{driver}",
            f"=C{index}-E{index}",
            f"=B{index}*'Forecast Drivers'!D{driver}",
            f"=MAX(0,D{index}*Assumptions!$B$3)",
            f"=D{index}-F{index}",
            f"=B{index}*'Forecast Drivers'!E{driver}",
            f"=B{index}*'Forecast Drivers'!F{driver}",
            nwc_change,
            f"=G{index}+E{index}-H{index}-J{index}",
        ])

    dcf = wb.create_sheet("DCF Valuation")
    dcf.append(["Metric", "Value (reporting currency / units)"])
    dcf.append(["PV explicit cash flows", None])
    dcf.append(["PV terminal value", None])
    dcf.append(["Enterprise value", None])
    dcf.append(["Debt", "=Assumptions!B6"])
    dcf.append(["Cash", "=Assumptions!B7"])
    dcf.append(["Equity value", "=B4-B5+B6"])
    dcf.append(["Terminal value", None])
    dcf.append(["Terminal value share (%)", "=IFERROR(B3/B4*100,0)"])

    dcf["B8"] = (
        f"=Forecast!K{len(result['forecast'])+1}"
        "*(1+Assumptions!B5)/(Assumptions!B4-Assumptions!B5)"
    )

    dcf["D1"] = "Year"
    dcf["E1"] = "UFCF"
    dcf["F1"] = "Discount factor"
    dcf["G1"] = "Present value"

    for index, row in enumerate(result["forecast"], start=2):
        period = index - 1
        dcf.cell(index, 4, row["year"])
        dcf.cell(index, 5, f"=Forecast!K{index}")
        dcf.cell(index, 6, f"=1/(1+Assumptions!B4)^{period}")
        dcf.cell(index, 7, f"=E{index}*F{index}")

    last_schedule_row = len(result["forecast"]) + 1
    dcf["B2"] = f"=SUM(G2:G{last_schedule_row})"
    dcf["B3"] = (
        f"=B8/(1+Assumptions!B4)^{len(result['forecast'])}"
    )
    dcf["B4"] = "=B2+B3"

    assumption_sheet = wb.create_sheet("Assumptions")
    assumption_sheet.append(["Assumption", "Value"])
    for key, value in assumptions.items():
        if isinstance(value, list):
            value = ", ".join(map(str, value))
        assumption_sheet.append([key, value])
        if key in ("tax_rate", "wacc", "terminal_growth"):
            assumption_sheet.cell(
                assumption_sheet.max_row, 2
            ).number_format = "0.00%"

    sensitivity = wb.create_sheet("Sensitivity")
    sens = result["sensitivity"]
    sensitivity.append([
        "Terminal growth / WACC (%)"
    ] + sens["wacc_pct"])

    for row_index, row in enumerate(sens["rows"], start=2):
        sensitivity.cell(row_index, 1, row["terminal_growth_pct"])
        for col_index, wacc_pct in enumerate(sens["wacc_pct"], start=2):
            wacc_cell = f"{get_column_letter(col_index)}$1"
            growth_cell = f"$A{row_index}"
            terms = [
                f"Forecast!$K${i+2}/(1+{wacc_cell}/100)^{i+1}"
                for i in range(len(result["forecast"]))
            ]
            terminal = (
                f"Forecast!$K${len(result['forecast'])+1}"
                f"*(1+{growth_cell}/100)"
                f"/({wacc_cell}/100-{growth_cell}/100)"
                f"/(1+{wacc_cell}/100)^{len(result['forecast'])}"
            )
            formula = (
                f'=IF({wacc_cell}<={growth_cell},NA(),'
                + "+".join(terms)
                + f"+{terminal}"
                + ")"
            )
            sensitivity.cell(row_index, col_index, formula)

    mc_sheet = wb.create_sheet("Monte Carlo")
    mc = result["monte_carlo"]
    mc_sheet.append(["Metric", "Value"])
    for label, key in [
        ("Simulations requested", "requested_simulations"),
        ("Simulations used", "simulations_used"),
        ("Simulations rejected", "simulations_rejected"),
        ("10th percentile EV", "p10_enterprise_value"),
        ("Median EV", "median_enterprise_value"),
        ("90th percentile EV", "p90_enterprise_value"),
        ("Mean EV", "mean_enterprise_value"),
        ("Methodology", "methodology"),
    ]:
        mc_sheet.append([label, mc.get(key)])
    mc_sheet.append([])
    mc_sheet.append(["Simulation assumption", "Value"])
    for key, value in mc.get("assumptions", {}).items():
        mc_sheet.append([key, value])

    limitations = wb.create_sheet("Limitations")
    limitations.append(["Model warnings and limitations"])
    for warning in result["warnings"]:
        limitations.append([warning])
    limitations.append([])
    limitations.append(["Verdict rationale"])
    for reason in verdict["reasons"]:
        limitations.append([reason])
    limitations.append([])
    limitations.append(["Interpretation"])
    limitations.append([verdict["interpretation"]])

    policy = wb.create_sheet("Accounting Policies")
    settings = result.get("reporting_settings", {})
    policy.append(["ACCOUNTING FRAMEWORK AND POLICY REVIEW", ""])
    policy.append(["Selected framework", settings.get("accounting_framework", "IFRS")])
    policy.append(["Framework status", "Reporting selection only; compliance is not certified"])
    policy.append(["Currency", settings.get("reporting_currency", "USD")])
    policy.append(["Financial units", settings.get("financial_units", "millions")])
    policy.append([])
    policy.append(["Accounting topic", "Review required"])
    for topic, note in [
        ("Revenue recognition", "Assess contract identification, performance obligations, timing and disclosures."),
        ("Leases", "Assess lease identification, recognition, measurement and presentation."),
        ("Research and development", "Assess research expense and development capitalization criteria."),
        ("Goodwill and impairment", "Assess impairment testing, cash-generating units and reporting requirements."),
        ("Inventory", "Assess cost formulas, measurement and write-down requirements."),
        ("Cash flow presentation", "Review classification and presentation policy choices."),
        ("Provisions and contingencies", "Assess recognition, measurement and disclosure requirements."),
        ("Financial instruments", "Assess classification, measurement, impairment and hedge accounting."),
    ]:
        policy.append([topic, note])
    policy.append([])
    policy.append(["Important", "Framework selection does not automatically convert historical accounting or certify IFRS / US GAAP compliance."])

    for ws in wb.worksheets:
        ws.freeze_panes = "A2"
        ws.sheet_view.showGridLines = False
        ws.sheet_view.showGridLines = False
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="172B4D")
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        for column in ws.columns:
            values = [
                len(str(cell.value or ""))
                for cell in list(column)[:100]
            ]
            width = min(max(max(values, default=10) + 2, 12), 48)
            ws.column_dimensions[get_column_letter(column[0].column)].width = width
        for row in ws.iter_rows():
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)

    if "Forecast Drivers" in wb.sheetnames:
        ws = wb["Forecast Drivers"]
        for row in range(2, ws.max_row + 1):
            for col in range(2, 7):
                ws.cell(row, col).number_format = "0.00%"
        ws.freeze_panes = "B2"

    # Financial model display formats.
    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    wb.calculation.calcMode = "auto"

    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                header = str(ws.cell(1, cell.column).value or "").lower()
                if header in ("year", "forecast year"):
                    cell.number_format = "0"
                elif "percentage" in header or header.endswith("(%)"):
                    cell.number_format = '0.0"%"'
                elif isinstance(cell.value, (int, float)) and cell.row > 1:
                    cell.number_format = '#,##0.00;[Red](#,##0.00);-'

    # Explicit percentage formats for assumptions and Monte Carlo parameters.
    if "Assumptions" in wb.sheetnames:
        ws = wb["Assumptions"]
        for row in range(2, ws.max_row + 1):
            key = str(ws.cell(row, 1).value or "")
            if key in ("tax_rate", "wacc", "terminal_growth"):
                ws.cell(row, 2).number_format = "0.0%"

    if "Sensitivity" in wb.sheetnames:
        ws = wb["Sensitivity"]
        for cell in ws[1][1:]:
            cell.number_format = '0.0"%"'
        for row in range(2, ws.max_row + 1):
            ws.cell(row, 1).number_format = '0.0"%"'

    output = io.BytesIO()
    wb.save(output)
    return output.getvalue()


def build_pdf_report(result: dict[str, Any]) -> bytes:
    output = io.BytesIO()
    doc = SimpleDocTemplate(
        output, pagesize=A4,
        rightMargin=17 * mm, leftMargin=17 * mm,
        topMargin=17 * mm, bottomMargin=17 * mm,
        title=f"{result['company_name']} - FinSight ML Valuation Report",
        author="FinSight ML",
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="ReportTitle", parent=styles["Title"],
        fontSize=21, leading=26, textColor=colors.HexColor("#172B4D"),
        alignment=TA_CENTER, spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        name="Section", parent=styles["Heading2"],
        textColor=colors.HexColor("#172B4D"),
        spaceBefore=13, spaceAfter=7,
    ))
    styles.add(ParagraphStyle(
        name="SmallNote", parent=styles["BodyText"],
        fontSize=8, leading=11, textColor=colors.HexColor("#555555"),
    ))

    story = []
    valuation = result["company_valuation"]
    verdict = result["verdict"]
    assumptions = result["assumptions"]
    mc = result["monte_carlo"]

    story.append(Paragraph("FINSIGHT ML", styles["ReportTitle"]))
    story.append(Paragraph("Company Valuation Report", styles["Heading2"]))
    story.append(Paragraph(
        f"<b>{result['company_name']}</b><br/>"
        f"Historical period: {result['historical_period'][0]}–"
        f"{result['historical_period'][1]}<br/>"
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        styles["BodyText"],
    ))

    def add_table(headers: list[str], rows: list[list[Any]], widths=None):
        data = _table_data(headers, rows)
        table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#172B4D")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D8DEE8")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.white, colors.HexColor("#F2F5F9")
            ]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(table)
        story.append(Spacer(1, 7))

    story.append(Paragraph(
        f"Financial amounts are expressed in {result.get('reporting_settings', {}).get('reporting_currency', 'USD')} "
        f"{result.get('reporting_settings', {}).get('financial_units', 'millions')}. "
        "No automatic unit conversion is performed.",
        styles["SmallNote"],
    ))
    story.append(Spacer(1, 5))
    story.append(Paragraph("Executive Summary", styles["Section"]))
    add_table(["Metric", "Result"], [
        ["Enterprise value", valuation["enterprise_value"]],
        ["Equity value", valuation["equity_value"]],
        ["PV of explicit cash flows", valuation["pv_explicit_cash_flows"]],
        ["PV of terminal value", valuation["pv_terminal_value"]],
        ["Terminal value share (%)", valuation["terminal_value_share_pct"]],
        ["Conclusion", verdict["label"]],
        ["Confidence classification", verdict["confidence"]],
    ])

    settings = result.get("reporting_settings", {})
    currency = settings.get("reporting_currency", "USD")
    units = settings.get("financial_units", "millions")
    framework = settings.get("accounting_framework", "IFRS")
    story.append(Paragraph(
        f"Reporting basis: {framework} | Currency: {currency} | "
        f"Financial amounts: {currency} {units}",
        styles["BodyText"],
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "The selected framework is a reporting preference, not a certification "
        "of accounting compliance. Accounting policies and source financial "
        "statements require independent review. No automatic currency or "
        "accounting conversion is performed.",
        styles["SmallNote"],
    ))
    story.append(Paragraph(
        "Accounting Framework and Reporting Basis",
        styles["Section"],
    ))
    story.append(Paragraph(
        f"Selected framework: <b>{framework}</b><br/>"
        f"Reporting currency: <b>{currency}</b><br/>"
        f"Financial units: <b>{units}</b>",
        styles["BodyText"],
    ))
    story.append(Spacer(1, 7))
    story.append(Paragraph(
        "Policy review checklist: revenue recognition, leases, research and "
        "development, goodwill impairment, inventory, cash flow presentation, "
        "provisions and financial instruments. Framework-specific accounting "
        "treatments must be assessed against the applicable standards.",
        styles["SmallNote"],
    ))

    story.append(Paragraph("Valuation Assumptions", styles["Section"]))
    def format_assumption(key, value):
        if isinstance(value, list):
            return ", ".join(map(str, value))
        if key in ("tax_rate", "wacc", "terminal_growth"):
            return f"{float(value) * 100:.2f}%"
        return value

    add_table(["Assumption", "Value"], [
        [key, format_assumption(key, value)]
        for key, value in assumptions.items()
    ])

    story.append(Paragraph("Historical Profitability", styles["Section"]))
    add_table(
        ["Year", "EBITDA", "EBIT", "NOPAT", "UFCF"],
        [[r["year"], r["ebitda"], r["ebit"], r["nopat"], r["ufcf"]]
         for r in result["historical_profitability"]],
    )

    story.append(Paragraph("Forecast and Unlevered Free Cash Flow", styles["Section"]))
    add_table(
        ["Year", "Revenue", "EBITDA", "EBIT", "CapEx", "Change NWC", "UFCF"],
        [[r["year"], r["revenue"], r["ebitda"], r["ebit"],
          r["capex"], r["change_in_nwc"], r["ufcf"]]
         for r in result["forecast"]],
    )

    story.append(Paragraph("DCF Valuation Bridge", styles["Section"]))
    add_table(["Metric", "Value"], [
        ["PV of explicit cash flows", valuation["pv_explicit_cash_flows"]],
        ["PV of terminal value", valuation["pv_terminal_value"]],
        ["Enterprise value", valuation["enterprise_value"]],
        ["Debt", assumptions["debt"]],
        ["Cash", assumptions["cash"]],
        ["Equity value", valuation["equity_value"]],
    ])

    story.append(Paragraph("Sensitivity Analysis", styles["Section"]))
    sens = result["sensitivity"]
    sensitivity_rows = [
        [row["terminal_growth_pct"]] + row["values"]
        for row in sens["rows"]
    ]
    add_table(
        ["Growth / WACC"] + sens["wacc_pct"],
        sensitivity_rows,
    )

    story.append(Paragraph("Monte Carlo Analysis", styles["Section"]))
    add_table(["Metric", "Result"], [
        ["Simulations used", mc["simulations_used"]],
        ["10th percentile EV", mc["p10_enterprise_value"]],
        ["Median EV", mc["median_enterprise_value"]],
        ["90th percentile EV", mc["p90_enterprise_value"]],
        ["Mean EV", mc["mean_enterprise_value"]],
    ])
    add_table(
        ["Simulation assumption", "Value"],
        list(mc.get("assumptions", {}).items()),
    )
    story.append(Paragraph(mc["methodology"], styles["SmallNote"]))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Monte Carlo percentiles describe illustrative simulated scenarios. "
        "The distributions are not empirically calibrated and are not "
        "statistical confidence intervals.",
        styles["SmallNote"],
    ))

    story.append(Paragraph("Model Limitations and Warnings", styles["Section"]))
    for warning in result["warnings"]:
        story.append(Paragraph(f"• {warning}", styles["BodyText"]))
        story.append(Spacer(1, 3))

    story.append(Paragraph("Analyst Interpretation", styles["Section"]))
    story.append(Paragraph(verdict["interpretation"], styles["BodyText"]))
    for reason in verdict["reasons"]:
        story.append(Paragraph(f"• {reason}", styles["BodyText"]))

    story.append(Spacer(1, 12))
    story.append(Paragraph(
        "This report is generated from user-supplied historical financials "
        "and model assumptions. Forecasts and valuation outputs are estimates, "
        "not guarantees. This report is not a buy or sell recommendation. "
        "Verify source financial statements, accounting policies, debt, cash, "
        "share count and market data independently.",
        styles["SmallNote"],
    ))

    doc.build(story)
    return output.getvalue()
