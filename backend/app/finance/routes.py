"""Phase 10 finance and accounting REST APIs."""

import uuid
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..bos.policies import get_authorized_business, log_bos_event
from .models import (
    FinanceSettings, FinancePeriod, FinanceAccount, FinanceJournal,
    FinanceJournalLine, FinanceTransaction,
)

finance_blueprint = Blueprint("finance", __name__)

ACCOUNT_TYPES = {"asset", "liability", "equity", "income", "expense"}
NORMAL_BALANCES = {"asset": "debit", "expense": "debit", "liability": "credit", "equity": "credit", "income": "credit"}
DEFAULT_ACCOUNTS = [
    ("1000", "Cash", "asset"), ("1100", "Bank", "asset"), ("1200", "Accounts Receivable", "asset"),
    ("1500", "Fixed Assets", "asset"), ("2000", "Accounts Payable", "liability"),
    ("2100", "Tax Payable", "liability"), ("3000", "Owner Equity", "equity"),
    ("4000", "Sales Revenue", "income"), ("5000", "Cost of Sales", "expense"),
    ("6000", "Operating Expenses", "expense"),
]


def valid_uuid(value):
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError):
        return None


def decimal_value(value, field, required=True):
    if value in (None, "") and not required:
        return Decimal("0"), None
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None, f"{field} must be numeric"
    if not number.is_finite() or number < 0:
        return None, f"{field} must be a non-negative number"
    return number, None


def iso_datetime(value, field, required=True):
    if value in (None, ""):
        if required:
            return None, f"{field} is required"
        return None, None
    if not isinstance(value, str):
        return None, f"{field} must be ISO-8601"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed, None
    except ValueError:
        return None, f"{field} must be ISO-8601"


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify(error={"code": "VALIDATION_ERROR", "message": "A JSON object is required"}), 400)
    if len(request.get_data(cache=True)) > 65536:
        return None, (jsonify(error={"code": "PAYLOAD_TOO_LARGE", "message": "Request body is too large"}), 413)
    return data, None


def serialize_account(row):
    return {"id": str(row.id), "code": row.code, "name": row.name,
            "account_type": row.account_type, "normal_balance": row.normal_balance,
            "parent_account_id": str(row.parent_account_id) if row.parent_account_id else None,
            "status": row.status}


def serialize_period(row):
    return {"id": str(row.id), "name": row.name, "start_date": row.start_date.isoformat(),
            "end_date": row.end_date.isoformat(), "status": row.status,
            "closed_at": row.closed_at.isoformat() if row.closed_at else None}


def serialize_journal(row):
    lines = [{
        "id": str(line.id), "account_id": str(line.account_id),
        "debit": str(line.debit), "credit": str(line.credit), "description": line.description,
    } for line in db.session.query(FinanceJournalLine).filter_by(journal_id=row.id).all()]
    return {"id": str(row.id), "reference": row.reference, "description": row.description,
            "entry_date": row.entry_date.isoformat(), "source_type": row.source_type,
            "status": row.status, "period_id": str(row.period_id) if row.period_id else None,
            "posted_at": row.posted_at.isoformat() if row.posted_at else None, "lines": lines}


def find_open_period(business_id, entry_date):
    period = db.session.query(FinancePeriod).filter(
        FinancePeriod.business_id == business_id,
        FinancePeriod.status == "open",
        FinancePeriod.start_date <= entry_date,
        FinancePeriod.end_date >= entry_date,
    ).first()
    return period


@finance_blueprint.route("/finance/settings", methods=["GET", "PATCH"])
def settings():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "PATCH")
    if error:
        return error
    row = db.session.query(FinanceSettings).filter_by(business_id=business.id).first()
    if request.method == "GET":
        if not row:
            return jsonify(settings={"base_currency": business.default_currency or "KES",
                                     "accounting_method": "accrual", "fiscal_year_start_month": 1,
                                     "tax_country": "KE", "vat_registered": False,
                                     "tax_registration_number": None, "invoice_prefix": "INV"})
        return jsonify(settings={"base_currency": row.base_currency, "accounting_method": row.accounting_method,
                                 "fiscal_year_start_month": row.fiscal_year_start_month,
                                 "tax_country": row.tax_country, "vat_registered": row.vat_registered,
                                 "tax_registration_number": row.tax_registration_number,
                                 "invoice_prefix": row.invoice_prefix})
    data, error = body()
    if error:
        return error
    if not row:
        row = FinanceSettings(business_id=business.id, updated_by_user_id=current.user_id)
        db.session.add(row)
    if "base_currency" in data:
        currency = str(data["base_currency"] or "").strip().upper()
        if len(currency) != 3:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "base_currency must be a three-letter code"}), 400
        row.base_currency = currency
    if "accounting_method" in data:
        if data["accounting_method"] not in {"accrual", "cash"}:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "accounting_method is invalid"}), 400
        row.accounting_method = data["accounting_method"]
    if "fiscal_year_start_month" in data:
        if not isinstance(data["fiscal_year_start_month"], int) or not 1 <= data["fiscal_year_start_month"] <= 12:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "fiscal_year_start_month must be 1 through 12"}), 400
        row.fiscal_year_start_month = data["fiscal_year_start_month"]
    if "tax_country" in data:
        country = str(data["tax_country"] or "").strip().upper()
        if len(country) != 2:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "tax_country must be a two-letter code"}), 400
        row.tax_country = country
    if "vat_registered" in data:
        if not isinstance(data["vat_registered"], bool):
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "vat_registered must be a boolean"}), 400
        row.vat_registered = data["vat_registered"]
    if "tax_registration_number" in data:
        row.tax_registration_number = str(data["tax_registration_number"] or "")[:64] or None
    if "invoice_prefix" in data:
        prefix = str(data["invoice_prefix"] or "INV").strip().upper()[:16]
        if not prefix:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "invoice_prefix is required"}), 400
        row.invoice_prefix = prefix
    row.updated_by_user_id = current.user_id
    db.session.flush()
    log_bos_event(business.id, current.user_id, "finance_settings_updated", "finance_settings", row.id)
    db.session.commit()
    return jsonify(status="ok")


@finance_blueprint.route("/finance/accounts", methods=["GET", "POST"])
def accounts():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(FinanceAccount).filter_by(business_id=business.id).order_by(FinanceAccount.code).all()
        return jsonify(accounts=[serialize_account(row) for row in rows])
    data, error = body()
    if error:
        return error
    code = str(data.get("code") or "").strip().upper()[:32]
    name = str(data.get("name") or "").strip()[:180]
    account_type = str(data.get("account_type") or "").lower()
    if not code or not name or account_type not in ACCOUNT_TYPES:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "code, name and a valid account_type are required"}), 400
    if db.session.query(FinanceAccount).filter_by(business_id=business.id, code=code).first():
        return jsonify(error={"code": "CONFLICT", "message": "An account with this code already exists"}), 409
    parent = valid_uuid(data.get("parent_account_id"))
    if parent:
        parent_row = db.session.get(FinanceAccount, parent)
        if not parent_row or parent_row.business_id != business.id:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Parent account is not in this business"}), 400
    row = FinanceAccount(business_id=business.id, code=code, name=name, account_type=account_type,
                         normal_balance=NORMAL_BALANCES[account_type], parent_account_id=parent,
                         description=str(data.get("description") or "")[:800] or None)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "finance_account_created", "finance_account", row.id)
    db.session.commit()
    return jsonify(account=serialize_account(row)), 201


@finance_blueprint.post("/finance/accounts/seed")
def seed_accounts():
    data, error = body()
    if error:
        return error
    current, business, error = get_authorized_business(data.get("business_id"), edit=True)
    if error:
        return error
    existing = db.session.query(FinanceAccount).filter_by(business_id=business.id).count()
    if existing:
        return jsonify(status="ok", created=0)
    created = 0
    for code, name, account_type in DEFAULT_ACCOUNTS:
        db.session.add(FinanceAccount(business_id=business.id, code=code, name=name,
                                      account_type=account_type, normal_balance=NORMAL_BALANCES[account_type]))
        created += 1
    log_bos_event(business.id, current.user_id, "finance_chart_seeded", "finance_account")
    db.session.commit()
    return jsonify(status="ok", created=created)


@finance_blueprint.route("/finance/periods", methods=["GET", "POST"])
def periods():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(FinancePeriod).filter_by(business_id=business.id).order_by(FinancePeriod.start_date.desc()).all()
        return jsonify(periods=[serialize_period(row) for row in rows])
    data, error = body()
    if error:
        return error
    name = str(data.get("name") or "").strip()[:32]
    start, start_error = iso_datetime(data.get("start_date"), "start_date")
    end, end_error = iso_datetime(data.get("end_date"), "end_date")
    if not name or start_error or end_error or end <= start:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": start_error or end_error or "Period name is required and end_date must follow start_date"}), 400
    if db.session.query(FinancePeriod).filter_by(business_id=business.id, name=name).first():
        return jsonify(error={"code": "CONFLICT", "message": "A period with this name already exists"}), 409
    row = FinancePeriod(business_id=business.id, name=name, start_date=start, end_date=end)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "finance_period_created", "finance_period", row.id)
    db.session.commit()
    return jsonify(period=serialize_period(row)), 201


@finance_blueprint.post("/finance/periods/<period_id>/close")
def close_period(period_id):
    pid = valid_uuid(period_id)
    row = db.session.get(FinancePeriod, pid) if pid else None
    if not row:
        return jsonify(error={"code": "NOT_FOUND", "message": "Financial period not found"}), 404
    current, business, error = get_authorized_business(row.business_id, edit=True)
    if error:
        return error
    row.status = "closed"
    row.closed_by_user_id = current.user_id
    row.closed_at = datetime.now(timezone.utc)
    log_bos_event(business.id, current.user_id, "finance_period_closed", "finance_period", row.id)
    db.session.commit()
    return jsonify(period=serialize_period(row))


@finance_blueprint.route("/finance/journals", methods=["GET", "POST"])
def journals():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(FinanceJournal).filter_by(business_id=business.id).order_by(FinanceJournal.entry_date.desc()).limit(200).all()
        return jsonify(journals=[serialize_journal(row) for row in rows])
    data, error = body()
    if error:
        return error
    description = str(data.get("description") or "").strip()[:255]
    entry_date, date_error = iso_datetime(data.get("entry_date"), "entry_date")
    lines = data.get("lines")
    if not description or date_error or not isinstance(lines, list) or len(lines) < 2:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": date_error or "Description and at least two journal lines are required"}), 400
    period = find_open_period(business.id, entry_date)
    if not period:
        return jsonify(error={"code": "CONFLICT", "message": "No open financial period covers the entry date"}), 409
    total_debit = Decimal("0")
    total_credit = Decimal("0")
    prepared = []
    for index, raw in enumerate(lines):
        if not isinstance(raw, dict):
            return jsonify(error={"code": "VALIDATION_ERROR", "message": f"Journal line {index + 1} is invalid"}), 400
        account_id = valid_uuid(raw.get("account_id"))
        account = db.session.get(FinanceAccount, account_id) if account_id else None
        if not account or account.business_id != business.id or account.status != "active":
            return jsonify(error={"code": "VALIDATION_ERROR", "message": f"Journal line {index + 1} uses an invalid account"}), 400
        debit, debit_error = decimal_value(raw.get("debit", 0), f"line {index + 1} debit")
        credit, credit_error = decimal_value(raw.get("credit", 0), f"line {index + 1} credit")
        if debit_error or credit_error:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": debit_error or credit_error}), 400
        if (debit > 0 and credit > 0) or (debit == 0 and credit == 0):
            return jsonify(error={"code": "VALIDATION_ERROR", "message": f"Journal line {index + 1} must have debit or credit, not both"}), 400
        total_debit += debit
        total_credit += credit
        prepared.append((account, debit, credit, str(raw.get("description") or "")[:255]))
    if total_debit != total_credit:
        return jsonify(error={"code": "UNBALANCED_JOURNAL", "message": "Total debits must equal total credits"}), 400
    row = FinanceJournal(business_id=business.id, period_id=period.id,
                         reference=str(data.get("reference") or "")[:64] or None,
                         description=description, entry_date=entry_date,
                         source_type=str(data.get("source_type") or "manual")[:32],
                         source_id=valid_uuid(data.get("source_id")),
                         created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    for account, debit, credit, line_description in prepared:
        db.session.add(FinanceJournalLine(journal_id=row.id, account_id=account.id,
                                          debit=debit, credit=credit, description=line_description or None))
    log_bos_event(business.id, current.user_id, "finance_journal_created", "finance_journal", row.id)
    db.session.commit()
    return jsonify(journal=serialize_journal(row)), 201


@finance_blueprint.post("/finance/journals/<journal_id>/post")
def post_journal(journal_id):
    jid = valid_uuid(journal_id)
    row = db.session.get(FinanceJournal, jid) if jid else None
    if not row:
        return jsonify(error={"code": "NOT_FOUND", "message": "Journal not found"}), 404
    current, business, error = get_authorized_business(row.business_id, edit=True)
    if error:
        return error
    if row.status != "draft":
        return jsonify(error={"code": "CONFLICT", "message": "Only draft journals can be posted"}), 409
    period = db.session.get(FinancePeriod, row.period_id) if row.period_id else None
    if not period or period.status != "open":
        return jsonify(error={"code": "CONFLICT", "message": "The journal period is closed or unavailable"}), 409
    lines = db.session.query(FinanceJournalLine).filter_by(journal_id=row.id).all()
    debit = sum((Decimal(str(line.debit)) for line in lines), Decimal("0"))
    credit = sum((Decimal(str(line.credit)) for line in lines), Decimal("0"))
    if debit != credit:
        return jsonify(error={"code": "UNBALANCED_JOURNAL", "message": "A posted journal must remain balanced"}), 400
    row.status = "posted"
    row.posted_by_user_id = current.user_id
    row.posted_at = datetime.now(timezone.utc)
    log_bos_event(business.id, current.user_id, "finance_journal_posted", "finance_journal", row.id)
    db.session.commit()
    return jsonify(journal=serialize_journal(row))


@finance_blueprint.post("/finance/journals/<journal_id>/reverse")
def reverse_journal(journal_id):
    jid = valid_uuid(journal_id)
    original = db.session.get(FinanceJournal, jid) if jid else None
    if not original:
        return jsonify(error={"code": "NOT_FOUND", "message": "Journal not found"}), 404
    current, business, error = get_authorized_business(original.business_id, edit=True)
    if error:
        return error
    if original.status != "posted":
        return jsonify(error={"code": "CONFLICT", "message": "Only posted journals can be reversed"}), 409
    period = find_open_period(business.id, datetime.now(timezone.utc))
    if not period:
        return jsonify(error={"code": "CONFLICT", "message": "No open financial period is available"}), 409
    reversal = FinanceJournal(business_id=business.id, period_id=period.id,
                              reference=f"REV-{str(original.id)[:8]}", description=f"Reversal: {original.description}",
                              entry_date=datetime.now(timezone.utc), source_type="reversal",
                              reversal_of_id=original.id, status="posted",
                              posted_by_user_id=current.user_id, posted_at=datetime.now(timezone.utc),
                              created_by_user_id=current.user_id)
    db.session.add(reversal)
    db.session.flush()
    for line in db.session.query(FinanceJournalLine).filter_by(journal_id=original.id).all():
        db.session.add(FinanceJournalLine(journal_id=reversal.id, account_id=line.account_id,
                                          debit=line.credit, credit=line.debit,
                                          description="Automatic reversal"))
    original.status = "reversed"
    log_bos_event(business.id, current.user_id, "finance_journal_reversed", "finance_journal", original.id,
                  metadata={"reversal_journal_id": str(reversal.id)})
    db.session.commit()
    return jsonify(journal=serialize_journal(reversal)), 201


@finance_blueprint.route("/finance/transactions", methods=["GET", "POST"])
def transactions():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(FinanceTransaction).filter_by(business_id=business.id).order_by(FinanceTransaction.transaction_date.desc()).limit(300).all()
        return jsonify(transactions=[{
            "id": str(row.id), "transaction_type": row.transaction_type,
            "transaction_date": row.transaction_date.isoformat(), "amount": str(row.amount),
            "currency": row.currency, "reference": row.reference, "description": row.description,
            "counterparty": row.counterparty, "status": row.status,
        } for row in rows])
    data, error = body()
    if error:
        return error
    transaction_type = str(data.get("transaction_type") or "").lower()
    if transaction_type not in {"income", "expense"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "transaction_type must be income or expense"}), 400
    amount, amount_error = decimal_value(data.get("amount"), "amount")
    entry_date, date_error = iso_datetime(data.get("transaction_date"), "transaction_date")
    description = str(data.get("description") or "").strip()[:255]
    if amount_error or date_error or not description or amount <= 0:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": amount_error or date_error or "Description is required and amount must be greater than zero"}), 400
    period = find_open_period(business.id, entry_date)
    if not period:
        return jsonify(error={"code": "CONFLICT", "message": "No open financial period covers the transaction date"}), 409
    category_id = valid_uuid(data.get("category_account_id"))
    payment_id = valid_uuid(data.get("payment_account_id"))
    category = db.session.get(FinanceAccount, category_id) if category_id else None
    payment = db.session.get(FinanceAccount, payment_id) if payment_id else None
    if not category or category.business_id != business.id:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "A valid category account is required"}), 400
    if not payment or payment.business_id != business.id:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "A valid payment account is required"}), 400
    if transaction_type == "income" and category.account_type != "income":
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Income category must be an income account"}), 400
    if transaction_type == "expense" and category.account_type != "expense":
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Expense category must be an expense account"}), 400
    if payment.account_type not in {"asset"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Payment account must be an asset account"}), 400
    journal = FinanceJournal(business_id=business.id, period_id=period.id,
                             reference=str(data.get("reference") or "")[:64] or None,
                             description=description, entry_date=entry_date,
                             source_type=transaction_type, status="posted",
                             posted_by_user_id=current.user_id, posted_at=datetime.now(timezone.utc),
                             created_by_user_id=current.user_id)
    db.session.add(journal)
    db.session.flush()
    if transaction_type == "income":
        db.session.add(FinanceJournalLine(journal_id=journal.id, account_id=payment.id, debit=amount))
        db.session.add(FinanceJournalLine(journal_id=journal.id, account_id=category.id, credit=amount))
    else:
        db.session.add(FinanceJournalLine(journal_id=journal.id, account_id=category.id, debit=amount))
        db.session.add(FinanceJournalLine(journal_id=journal.id, account_id=payment.id, credit=amount))
    row = FinanceTransaction(business_id=business.id, journal_id=journal.id,
                             transaction_type=transaction_type, transaction_date=entry_date,
                             amount=amount, currency=str(data.get("currency") or "KES")[:3].upper(),
                             reference=str(data.get("reference") or "")[:64] or None,
                             description=description, counterparty=str(data.get("counterparty") or "")[:180] or None,
                             category_account_id=category.id, payment_account_id=payment.id,
                             status="posted", created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    journal.source_id = row.id
    log_bos_event(business.id, current.user_id, f"finance_{transaction_type}_posted", "finance_transaction", row.id)
    db.session.commit()
    return jsonify(transaction={"id": str(row.id), "journal_id": str(journal.id),
                               "transaction_type": row.transaction_type, "amount": str(row.amount),
                               "status": row.status}), 201


@finance_blueprint.get("/finance/trial-balance")
def trial_balance():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    rows = []
    for account in db.session.query(FinanceAccount).filter_by(business_id=business.id, status="active").order_by(FinanceAccount.code).all():
        debit = Decimal("0")
        credit = Decimal("0")
        journal_ids = db.session.query(FinanceJournal.id).filter_by(business_id=business.id, status="posted").subquery()
        lines = db.session.query(FinanceJournalLine).filter(
            FinanceJournalLine.account_id == account.id,
            FinanceJournalLine.journal_id.in_(db.select(journal_ids.c.id)),
        ).all()
        for line in lines:
            debit += Decimal(str(line.debit))
            credit += Decimal(str(line.credit))
        rows.append({"account_id": str(account.id), "code": account.code, "name": account.name,
                     "account_type": account.account_type, "debit": str(debit),
                     "credit": str(credit), "balance": str(debit - credit)})
    return jsonify(trial_balance=rows)


@finance_blueprint.get("/finance/dashboard")
def dashboard():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    income = Decimal("0")
    expense = Decimal("0")
    transactions = db.session.query(FinanceTransaction).filter_by(business_id=business.id, status="posted").all()
    for row in transactions:
        if row.transaction_type == "income":
            income += Decimal(str(row.amount))
        else:
            expense += Decimal(str(row.amount))
    accounts = db.session.query(FinanceAccount).filter_by(business_id=business.id).count()
    journals = db.session.query(FinanceJournal).filter_by(business_id=business.id).count()
    periods = db.session.query(FinancePeriod).filter_by(business_id=business.id).count()
    return jsonify(dashboard={
        "revenue": str(income), "expenses": str(expense),
        "net_profit": str(income - expense),
        "accounts": accounts, "journals": journals, "periods": periods,
        "transaction_count": len(transactions),
    })
