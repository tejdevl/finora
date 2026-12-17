"""One short-lived parser process per upload. stdin and stdout are private pipes."""

import csv
import datetime
import io
import json
import os
import sys
import zipfile


class Invalid(Exception):
    pass


def limit_memory():
    if os.name == "nt":
        import ctypes as c

        kernel = c.WinDLL("kernel32", use_last_error=True)
        kernel.CreateJobObjectW.restype = c.c_void_p
        job = c.c_void_p(kernel.CreateJobObjectW(None, None))
        # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, Windows x64.
        info = c.create_string_buffer(144)
        c.c_uint.from_buffer(info, 16).value = 0x100
        c.c_size_t.from_buffer(info, 112).value = 768 << 20
        if (
            c.sizeof(c.c_void_p) != 8
            or not job
            or not kernel.SetInformationJobObject(job, 9, info, len(info))
            or not kernel.AssignProcessToJobObject(job, c.c_void_p(-1))
        ):
            raise Invalid("Parser memory protection unavailable.")
    else:
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (15, 16))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_AS, (1536 << 20, 1536 << 20))


def spreadsheet(data):
    from openpyxl import load_workbook

    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        entries = archive.infolist()
        names = archive.namelist()
        if (
            "xl/workbook.xml" not in names
            or len(entries) > 150
            or len(set(names)) != len(entries)
            or sum(i.file_size for i in entries) > 12 << 20
            or any(
                i.file_size > 180 * max(i.compress_size, 1)
                or i.compress_type not in (0, 8)
                or i.filename.lower().endswith(".bin")
                for i in entries
            )
        ):
            raise Invalid("Unsupported workbook or unsafe compression.")
    book = load_workbook(io.BytesIO(data), read_only=True, keep_links=False)
    try:
        if len(book.sheetnames) != 1:
            raise Invalid("Export one worksheet at a time.")
        sheet = book.active
        sheet.reset_dimensions()
        for row in sheet.rows:
            if any(cell.data_type in ("f", "e") for cell in row):
                raise Invalid(
                    "Use values only. Remove formulas and spreadsheet errors."
                )
            yield [
                cell.value.date()
                if isinstance(cell.value, datetime.datetime)
                else cell.value
                for cell in row
            ]
    finally:
        book.close()


def pdf(data, password):
    import pdfplumber
    from pdfminer.pdfdocument import PDFPasswordIncorrect

    try:
        with pdfplumber.open(io.BytesIO(data), password=password) as doc:
            if not 1 <= len(doc.pages) <= 40:
                raise Invalid("Use a PDF with 1–40 pages.")
            for page in doc.pages:
                text = page.extract_text()
                if not text.strip():
                    raise Invalid(
                        "Scanned or blank PDF page. Export a text PDF, CSV or XLSX."
                    )
                tables = [t for t in page.extract_tables() if t and len(t[0]) >= 3]
                if tables:
                    for table in tables:
                        yield from table
                elif "|" in text:
                    yield from csv.reader(text.splitlines(), delimiter="|")
                else:
                    raise Invalid("No supported PDF table. Export CSV or XLSX.")
                page.close()
    except (PDFPasswordIncorrect, pdfplumber.utils.exceptions.PdfminerException) as exc:
        if not isinstance(exc, PDFPasswordIncorrect) and not isinstance(
            exc.__context__, PDFPasswordIncorrect
        ):
            raise
        raise Invalid("Enter the correct PDF password.")


def delimited(data):
    text = data.decode("utf-8-sig")
    if any(ord(ch) < 32 and ch not in "\r\n\t" for ch in text):
        raise Invalid("Invalid CSV text.")
    sample = max(text.splitlines()[:30], key=lambda s: sum(s.count(c) for c in ",;\t|"))
    sep = max(",;\t|", key=sample.count)
    if sep not in sample:
        raise Invalid("Cannot identify CSV columns.")
    # Validate widths before pandas allocates a rectangular table.
    widths = []
    width = 0
    for n, row in enumerate(csv.reader(io.StringIO(text), delimiter=sep, strict=True)):
        widths.append(len(row))
        width = max(width, len(row))
        if n >= 1100 or width > 32:
            raise Invalid("Use at most 1,100 lines and 32 columns.")
    import pandas as pd

    frame = pd.read_csv(
        io.StringIO(text),
        sep=sep,
        header=None,
        names=range(width),
        dtype=str,
        na_filter=False,
        engine="python",
        skip_blank_lines=False,
    )
    for size, row in zip(
        widths, frame.fillna("").itertuples(index=False, name=None), strict=True
    ):
        yield row[:size]


def extract(fmt, data, password=""):
    if fmt == "pdf" and data.startswith(b"%PDF-"):
        source = pdf(data, password)
    elif fmt == "xlsx" and data.startswith(b"PK\x03\x04"):
        source = spreadsheet(data)
    elif fmt == "csv" and not data.startswith((b"%PDF", b"PK\x03\x04")):
        source = delimited(data)
    else:
        raise Invalid("Contents do not match the file extension.")
    rows = []
    for n, row in enumerate(source):
        cells = [str(v).strip() if v is not None else "" for v in row]
        if (
            n >= 1100
            or len(cells) > 32
            or any(len(v) > 2000 or "\x00" in v for v in cells)
        ):
            raise Invalid("Statement exceeds table limits. Split the file.")
        rows.append(cells)
    if len(json.dumps(rows)) > 350000:
        raise Invalid("Extracted text is too large. Split the file.")
    return rows


if __name__ == "__main__":
    try:
        limit_memory()
        password = json.loads(sys.stdin.buffer.readline())
        result = extract(sys.argv[1], sys.stdin.buffer.read(), password)
    except Invalid as exc:
        result = str(exc)
    except Exception:
        result = "Cannot read this file. Check its format and export again."
    print(json.dumps(result))
