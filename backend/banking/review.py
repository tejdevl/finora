"""Deterministic statement interpretation. All wire amounts are strings."""

import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal

from rest_framework.exceptions import ValidationError
from transactions.models import Posting

ALIASES = {
    "date": ["date", "transactiondate", "txndate", "trandate", "postingdate"],
    "description": [
        "description",
        "narration",
        "particulars",
        "remarks",
        "transactiondetails",
        "details",
    ],
    "reference": ["reference", "referenceno", "refno", "chequeno", "chqno", "utr"],
    "debit": [
        "debit",
        "withdrawal",
        "withdrawals",
        "debitamount",
        "withdrawalamt",
        "dr",
    ],
    "credit": ["credit", "deposit", "deposits", "creditamount", "depositamt", "cr"],
    "balance": ["balance", "closingbalance", "runningbalance", "availablebalance"],
    "amount": ["amount", "transactionamount"],
    "direction": ["drcr", "crdr", "type", "debitcredit"],
}
PROFILES = {
    "sbi": {"reference": ["refnochequeno", "refnochequenum"]},
    "hdfc": {"reference": ["chqrefno"]},
    "icici": {"description": ["transactionremarks"], "reference": ["chequenumber"]},
    "axis": {"description": ["particularsoftransaction"], "reference": ["chqnorefno"]},
    "kotak": {"reference": ["chqrefnumber"], "direction": ["drcrindicator"]},
    "canara": {
        "description": ["transactionparticulars"],
        "reference": ["chequereference"],
    },
}


def key(value):
    return re.sub(r"[^a-z0-9]", "", value.lower()).removesuffix("inr")


def suggest(bank, table):
    bank = "SBI" if key(bank).startswith("statebankofindia") else bank
    profile = next((p for p in PROFILES if key(bank).startswith(p)), "generic")
    aliases = PROFILES.get(profile, {})
    candidates = []
    for index, row in enumerate(table[:30]):
        mapping = {}
        for field, names in ALIASES.items():
            matches = [
                i for i, v in enumerate(row) if key(v) in names + aliases.get(field, [])
            ]
            if len(matches) == 1:
                mapping[field] = matches[0]
        candidates.append((len(mapping), -index, mapping))
    if not candidates or len(table) < 2 or max(map(len, table)) < 3:
        raise ValidationError("No transaction table found.")
    _, neg, mapping = max(candidates)
    return {"profile": profile, "header": -neg, "mapping": mapping}


def money(text):
    text = re.sub(r"^(?:₹|INR|Rs\.?)\s*", "", text.strip(), flags=re.I)
    if text in ("", "-", "—"):
        return None
    match = re.fullmatch(
        r"([+-]?)([0-9]{1,16}|[0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,2}(?:,[0-9]{2})+,[0-9]{3})(\.[0-9]{1,2})?\s*(CR|DR)?",
        text,
        re.I,
    )
    if not match:
        raise ValueError
    sign, whole, fraction, suffix = match.groups()
    if sign and suffix:
        raise ValueError
    amount = Decimal(whole.replace(",", "") + (fraction or ""))
    if amount >= 10**16:
        raise ValueError
    return (
        -amount if sign == "-" or (suffix or "").lower() == "dr" else amount
    ).quantize(Decimal(".01"))


def parse_date(text):
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d-%m-%y", "%d-%b-%Y", "%d-%b-%y", "%d %b %Y"):
        try:
            return (
                datetime.strptime(text.replace("/", "-").replace(".", "-"), fmt)
                .date()
                .isoformat()
            )
        except ValueError:
            pass
    raise ValueError


def normalize(values):
    errors = []
    try:
        date = parse_date(values["date"])
    except ValueError:
        date = None
        errors.append("Check date (day first or ISO)")
    if not values["description"] or len(values["reference"]) > 200:
        errors.append("Supply a description and a reference under 201 characters")
    amount = balance = None
    try:
        balance = money(values["balance"])
    except ValueError:
        errors.append("Invalid balance")
    try:
        if "amount" in values:
            amount = money(values["amount"])
            if "direction" in values:
                direction = key(values["direction"])
                if (
                    direction not in ("dr", "cr", "debit", "credit")
                    or amount is None
                    or amount < 0
                ):
                    raise ValueError
                if direction in ("dr", "debit"):
                    amount = -amount
            elif not re.search(r"^[+-]|(?:cr|dr)$", values["amount"], re.I):
                raise ValueError
        else:
            debit, credit = (
                money(values.get(k, "")) or Decimal("0.00") for k in ("debit", "credit")
            )
            if debit < 0 or credit < 0 or (debit and credit):
                raise ValueError
            amount = credit - debit
        if not amount:
            raise ValueError
    except ValueError:
        errors.append(
            "Use one positive debit or credit, or an explicitly signed amount"
        )
    return date, amount, balance, errors


def reconcile(rows, opening, closing, reverse):
    ordered = rows[::-1] if reverse else rows
    previous = opening
    checked = 0
    problems = []
    last = None
    for row in ordered:
        if row["errors"] or row["choice"] == "exclude":
            previous = last = None
            continue
        if last and row["date"] < last:
            problems.append("Check date order")
        last = row["date"]
        expected = previous + Decimal(row["amount"]) if previous is not None else None
        if row["balance"] is not None:
            previous = Decimal(row["balance"])
            if expected is not None:
                checked += 1
                if previous != expected:
                    problems.append(f"Balance mismatch on line {row['line']}")
        else:
            previous = expected
    if closing is not None and previous is not None and last:
        checked += 1
        if closing != previous:
            problems.append("Closing balance mismatch")
    return {"checks": checked, "warnings": list(dict.fromkeys(problems))}


def review(account, source, options):
    table = source["table"]
    header, mapping = options["header"], options["mapping"]
    if (
        not 0 <= header < len(table) - 1
        or not {"date", "description"} <= mapping.keys()
        or (
            not mapping.keys() <= ALIASES.keys()
            or len(set(mapping.values())) != len(mapping)
            or any(i < 0 or i >= len(table[header]) for i in mapping.values())
            or ("amount" in mapping) == bool({"debit", "credit"} & mapping.keys())
            or ("direction" in mapping and "amount" not in mapping)
        )
    ):
        raise ValidationError(
            "Map distinct columns for date, description and either debit/credit or amount."
        )
    edits = options["edits"]
    rows = []
    boundaries = {"opening": options["opening"], "closing": options["closing"]}
    for line, raw in enumerate(table, 1):
        if not any(raw) or raw == table[header]:
            continue
        labels = [key(v) for v in raw if v]
        boundary = next(
            (k for k in boundaries if labels[0] in (k, k + "balance")), None
        )
        if boundary and len(labels) == 2 and any(ch.isdigit() for ch in labels[-1]):
            if not boundaries[boundary]:
                boundaries[boundary] = next(v for v in reversed(raw) if v)
            continue
        if line <= header + 1:
            continue
        values = {k: raw[i] if i < len(raw) else "" for k, i in mapping.items()}
        if (
            rows
            and values["description"]
            and not values["date"]
            and all(not v or i == mapping["description"] for i, v in enumerate(raw))
        ):
            rows[-1]["values"]["description"] += "\n" + values["description"]
            rows[-1]["continuation"].append(line)
            continue
        rows.append({"line": line, "values": values, "continuation": []})
    if not rows or len(rows) > 1000:
        raise ValidationError("Select a header with 1–1,000 transaction rows below it.")
    try:
        opening, closing = (money(v) for v in boundaries.values())
    except ValueError:
        raise ValidationError("Check opening and closing balances.")
    for row in rows:
        edit = edits.get(str(row["line"]), {})
        values = row["values"]
        if not edit.get("values", {}).keys() <= mapping.keys():
            raise ValidationError("Review the column mapping again.")
        values.update(edit.get("values", {}))
        date, amount, balance, errors = normalize(
            {"reference": "", "balance": "", **values}
        )
        if any(table[row["line"] - 1][len(table[header]) :]):
            errors.append(
                "More cells than header columns. Exclude or fix the source file"
            )
        token = hashlib.sha256(f"{date}|{amount}".encode()).hexdigest()
        row.update(
            date=date,
            amount=str(amount) if amount else None,
            balance=str(balance) if balance is not None else None,
            errors=errors,
            fingerprint=token,
            choice=edit.get("choice", "auto"),
        )
    counts = Counter(r["fingerprint"] for r in rows if not r["errors"])
    existing = Counter()
    matches = defaultdict(list)
    for posting in (
        Posting.objects.for_user(account.owner)
        .filter(statement__account=account, fingerprint__in=list(counts))
        .order_by("id")
        .iterator()
    ):
        token = posting.fingerprint
        existing[token] += 1
        if len(matches[token]) < 3:
            matches[token].append(
                f"#{posting.statement_id} · {posting.description[:90]} · {posting.reference[:50]}"
            )
    ready = True
    count = 0
    for row in rows:
        token = row["fingerprint"]
        row["existing"] = existing[token]
        row["matches"] = matches[token]
        row["similar"] = counts[token] > 1
        choice = row["choice"]
        if choice == "exclude":
            continue
        if choice == "skip" and existing[token] and not row["errors"]:
            continue
        if (
            row["errors"]
            or choice == "skip"
            or ((existing[token] or row["similar"]) and choice != "keep")
        ):
            ready = False
        count += 1
    report = reconcile(rows, opening, closing, options["reverse"])
    result = dict(
        rows=rows, count=count, ready=ready and count > 0, **report, **boundaries
    )
    result["revision"] = hashlib.sha256(
        json.dumps([source["digest"], options, result], sort_keys=True).encode()
    ).hexdigest()
    return result
