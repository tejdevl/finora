"""Build all three downloads from one projection. No files are stored."""
import csv
import re
from decimal import Decimal
from io import BytesIO, StringIO
from textwrap import wrap

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen.canvas import Canvas
from rest_framework.exceptions import ValidationError

MIME = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv; charset=utf-8",
    "pdf": "application/pdf",
}
MEASURES = {
    "income": "Total income", "expenses": "Expenses", "savings": "Net savings",
    "salary": "Salary", "other": "Additional income", "deposits": "Deposits",
    "withdrawals": "Withdrawals",
}


def clean(value):
    return re.sub(r"[\x00-\x1f\x7f-\x9f\ufeff\ufffe\uffff]", " ", str(value))


def coverage(summary):
    if not summary["postings"]:
        return "No postings. Bank activity unknown."
    if summary["incomplete"]:
        return "Incomplete coverage. Some statement boundaries are missing."
    return "Boundary postings present. Coverage is not guaranteed."


def sections(report):
    c, p, recurring = report["current"], report["previous"], report["recurring"]
    yield "Finora", ["Report", "Selection"], [
        ("Currency", "INR"), ("Period", report["period"]), ("Account", report["account"]),
        ("Dates", f"{c['start']} to {c['end']}"), ("Coverage", coverage(c)),
        ("Previous", f"{p['start']} to {p['end']}"), ("Prior coverage", coverage(p)),
        ("Basis", "Recorded activity only. Blank totals indicate missing data. Rates require income."),
        ("Budgets", "Selected spending against full monthly limits. Summary takes precedence."),
        ("Goals", "Current virtual balances and dated entries only in All accounts."),
        ("Commitments", "Current active plans. Forecasts and matches never add to expenses."),
    ]

    def amount(data, key):
        if key in ("deposits", "withdrawals") and not data["postings"]:
            return None
        return Decimal(data["totals"][key]) if data["observed"] else None

    def rate(data):
        return Decimal(data["rate"]) if data["rate"] is not None else None

    yield "Summary", ["INR", "Selected", "Previous"], [
        *[(label, amount(c, key), amount(p, key)) for key, label in MEASURES.items()],
        ("Savings rate %", rate(c), rate(p)),
    ]
    yield "Insights", ["Observations"], [(note,) for note in report["insights"]]
    yield "Trends", ["Period", "Income", "Expenses", "Savings", "Coverage"], [
        (t["label"], *(Decimal(t[k]) if t["observed"] else None for k in ("income", "expenses", "savings")),
         "Missing" if not t["observed"] else "Partial" if t["incomplete"] else "Unverified")
        for t in report["trends"]
    ]
    yield "Categories", ["Category", "Spent"], [(r["name"], Decimal(r["amount"])) for r in report["categories"]]
    yield "Top merchants", ["Merchant estimate", "Count", "Spent"], [
        (r["name"], r["count"], Decimal(r["amount"])) for r in report["merchants"]]
    yield "Budgets", ["Month", "Scope", "Limit", "Spent", "Used %", "Over"], [
        (r["month"], ("Total - " if r["summary"] else "") + r["category"],
         Decimal(r["limit"]), Decimal(r["spent"]) if r["observed"] else None,
         Decimal(r["percent"]) if r["observed"] and r["percent"] else None,
         Decimal(r["overspent"]) if r["observed"] else None) for r in report["budgets"]]
    yield "Goals today", ["Goal", "Status", "Saved", "Target", "Progress %"], [
        (g["name"], g["status"], Decimal(g["saved"]), Decimal(g["target"]), Decimal(g["percent"]))
        for g in report["goals"]]
    yield "Virtual allocations", ["Date", "Goal", "Change"], [
        (a["date"], a["name"], Decimal(a["amount"])) for a in report["contributions"]]
    yield "Matched debits", ["Plan", "Recorded amount"], [
        (r["name"], Decimal(r["amount"])) for r in recurring["matched"]]
    yield "Estimates", ["Monthly INR", "Annual INR"], [(Decimal(recurring["monthly"]), Decimal(recurring["annual"]))]
    yield "Active plans", ["Plan", "Frequency", "Custom days", "Estimate per payment"], [
        (r["name"], r["frequency"], r["days"], Decimal(r["amount"])) for r in recurring["plans"]]
    yield "Transactions", ["Date", "Account", "Description", "Category", "Counted as", "Review", "INR"], [
        (r["date"], r["account"], r["description"], r["category"], r["counted"],
         "Yes" if r["uncertain"] else "", Decimal(r["amount"])) for r in report["rows"]]


def csv_file(report):
    out = StringIO(newline="")
    writer = csv.writer(out, quoting=csv.QUOTE_ALL)

    def safe(v):
        if not isinstance(v, str):
            return v
        text = clean(v)
        if text.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
            return "'" + text
        return text

    for title, header, rows in sections(report):
        writer.writerow([title])
        writer.writerow(header)
        writer.writerows([safe(v) for v in row] for row in rows)
        writer.writerow([])
    return out.getvalue().encode("utf-8-sig")


def workbook(report):
    book = Workbook()
    book.remove(book.active)
    for title, header, rows in sections(report):
        sheet = book.create_sheet(title)
        sheet.freeze_panes = "A2"
        sheet.append(header)
        for cell in sheet[1]:
            cell.fill = PatternFill("solid", fgColor="007858")
            cell.font = Font(color="FFFFFF", bold=True)
            sheet.column_dimensions[get_column_letter(cell.column)].width = (
                62 if cell.value in ("Description", "Selection", "Observations") else 25)
        for i, row in enumerate(rows, 2):
            for j, value in enumerate(row, 1):
                cell = sheet.cell(i, j)
                if isinstance(value, Decimal) and len(value.as_tuple().digits) > 15:
                    value = str(value)  # Excel otherwise loses paise
                if isinstance(value, str):
                    cell.value = clean(value)
                    cell.data_type = "s"
                else:
                    cell.value = value
                    if isinstance(value, Decimal):
                        cell.number_format = "#,##0.00"
    out = BytesIO()
    book.save(out)
    return out.getvalue()


def pdf(report):
    out = BytesIO()
    width, height = landscape(A4)
    doc = Canvas(out, pagesize=(width, height), pageCompression=1)
    doc.setTitle("Finora | Financial report")
    current = report["current"]

    def page():
        doc.setFillColor("#10243a")
        doc.rect(0, height - 55, width, 55, fill=1, stroke=0)
        doc.setFillColor("#77edbe")
        doc.setFont("Helvetica-Bold", 18)
        doc.drawString(32, height - 34, "Finora   /   Financial report")
        doc.setFont("Helvetica", 10)
        doc.setFillColor("white")
        doc.drawRightString(width - 32, height - 32, f"{current['start']}  to  {current['end']}    |    INR")
        doc.setFillColor("#445769")
        doc.drawString(32, 18, "Private   /   " + coverage(current))
        doc.drawRightString(width - 32, 18, f"Finora    {doc.getPageNumber()}")
        return height - 72

    y = page()
    for title, header, rows in sections(report):
        n = len(header)
        weights = [1] * n
        if title == "Transactions":
            weights = [10, 17, 34, 17, 14, 7, 23]
        elif title == "Finora":
            weights = [1, 4]
        widths = [(width - 64) * w / sum(weights) for w in weights]

        def heading(y):
            doc.setFillColor("#007858")
            doc.setFont("Helvetica-Bold", 12)
            doc.drawString(32, y - 10, title)
            doc.setFillColor("#dff7ef")
            doc.rect(32, y - 33, width - 64, 17, stroke=0, fill=1)
            doc.setFillColor("#10243a")
            doc.setFont("Helvetica-Bold", 9)
            for j, text in enumerate(header):
                doc.drawString(36 + sum(widths[:j]), y - 28, text)
            return y - 36

        if y < 110:
            doc.showPage()
            y = page()
        y = heading(y)
        for row in rows or [("No records",)]:
            cells = []
            for v, size in zip(row, widths):
                text = clean(v if v is not None else "").encode("cp1252", "replace").decode("cp1252")
                cells.append(wrap(text, max(1, int((size - 8) / 4.8))) or [""])
            for line in range(max(map(len, cells))):
                if y < 48:
                    doc.showPage()
                    y = heading(page())
                doc.setFont("Courier", 8)
                for j, lines in enumerate(cells):
                    if line < len(lines):
                        doc.drawString(36 + sum(widths[:j]), y - 9, lines[line])
                y -= 11
            y -= 5
        y -= 9
    doc.save()
    return out.getvalue()


def download(report, kind):
    if kind == "pdf" and (len(report["rows"]) + len(report["contributions"]) > 2000 or
                          sum(len(r["description"]) for r in report["rows"]) > 250000):
        raise ValidationError("PDF is too large. Shorten the range or use CSV or XLSX.")
    content = {"pdf": pdf, "csv": csv_file, "xlsx": workbook}[kind](report)
    response = HttpResponse(content, content_type=MIME[kind])
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    response["Cross-Origin-Resource-Policy"] = "same-origin"
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Disposition"] = f'attachment; filename="Finora-{report["current"]["start"]}.{kind}"'
    return response
