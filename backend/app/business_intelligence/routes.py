"""Phase 16 real-source Business Intelligence APIs."""

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from flask import Blueprint, jsonify, request
from sqlalchemy import func

from ..bos.models import BOSTask, BOSObjective, BOSApproval
from ..bos.policies import get_authorized_business, log_bos_event
from ..extensions import db
from ..finance.models import FinanceTransaction
from ..inventory_sales.models import INVStockBalance, SalesOrder
from ..marketing.models import MarketingCampaign
from ..phase12.models import CRMCustomer, CRMLead, HREmployee, PMProject, PMMilestone
from ..phase15.models import AutopilotConfig, AutomationExecution, Boardroom, BoardAction, BoardResolution
from .models import (
    BIDataSource, BIMetricDefinition, BIReport, BIReportVersion,
    BIInsight, BIAnomaly, BIForecast, BIBusinessHealthSnapshot,
)

business_intelligence_blueprint = Blueprint("business_intelligence", __name__)


def _uuid(value):
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError):
        return None


def _body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify(error={"code": "VALIDATION_ERROR", "message": "A JSON object is required"}), 400)
    if len(request.get_data(cache=True)) > 65536:
        return None, (jsonify(error={"code": "PAYLOAD_TOO_LARGE", "message": "Request body is too large"}), 413)
    return data, None


def _error(code, message, status):
    return jsonify(error={"code": code, "message": message}), status


def _period():
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=30)
    raw_start = request.args.get("period_start")
    raw_end = request.args.get("period_end")
    try:
        if raw_start:
            start = datetime.fromisoformat(raw_start.replace("Z", "+00:00"))
            if start.tzinfo is None:
                start = start.replace(tzinfo=timezone.utc)
        if raw_end:
            end = datetime.fromisoformat(raw_end.replace("Z", "+00:00"))
            if end.tzinfo is None:
                end = end.replace(tzinfo=timezone.utc)
    except ValueError:
        return None, None
    if end < start:
        return None, None
    return start, end


def _decimal(value):
    return Decimal(str(value or 0))


def _ensure_sources(business_id):
    sources = [
        ("finance_transactions", "Finance transactions", "finance_transactions", "finance"),
        ("sales_orders", "Sales orders", "sales_orders", "sales"),
        ("crm", "CRM leads and customers", "crm_leads/crm_customers", "customer"),
        ("inventory", "Inventory balances", "inv_stock_balances", "inventory"),
        ("marketing", "Marketing campaigns", "marketing_campaigns", "marketing"),
        ("hr", "Workforce", "hr_employees", "hr"),
        ("projects", "Projects and milestones", "pm_projects/pm_milestones", "project"),
        ("operations", "Tasks and approvals", "bos_tasks/bos_approvals", "operations"),
        ("boardroom", "Board governance", "boardrooms/board_actions/board_resolutions", "governance"),
        ("autopilot", "Autopilot executions", "automation_executions", "automation"),
    ]
    for code, name, table, category in sources:
        row = db.session.query(BIDataSource).filter_by(business_id=business_id, code=code).first()
        if not row:
            db.session.add(BIDataSource(
                business_id=business_id, code=code, name=name,
                source_table=table, data_category=category,
                freshness_at=datetime.now(timezone.utc),
            ))
    db.session.flush()


def _finance(business_id, start, end):
    rows = db.session.query(
        FinanceTransaction.transaction_type,
        func.coalesce(func.sum(FinanceTransaction.amount), 0),
    ).filter(
        FinanceTransaction.business_id == business_id,
        FinanceTransaction.status == "posted",
        FinanceTransaction.transaction_date >= start,
        FinanceTransaction.transaction_date <= end,
    ).group_by(FinanceTransaction.transaction_type).all()
    totals = {kind: _decimal(amount) for kind, amount in rows}
    revenue = totals.get("income", Decimal("0"))
    expenses = totals.get("expense", Decimal("0"))
    return {
        "revenue": str(revenue),
        "expenses": str(expenses),
        "net_profit": str(revenue - expenses),
        "source": "finance_transactions",
        "status": "verified" if rows else "insufficient_data",
    }


@business_intelligence_blueprint.get("/bi/dashboard")
def dashboard():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    start, end = _period()
    if not start:
        return _error("VALIDATION_ERROR", "period_start and period_end must be valid ISO-8601 values", 400)
    _ensure_sources(business.id)
    finance = _finance(business.id, start, end)
    sales = db.session.query(SalesOrder).filter(
        SalesOrder.business_id == business.id,
        SalesOrder.created_at >= start,
        SalesOrder.created_at <= end,
    ).all()
    sales_revenue = sum((_decimal(row.total_amount) for row in sales), Decimal("0"))
    active_tasks = db.session.query(BOSTask).filter(
        BOSTask.business_id == business.id,
        BOSTask.status.notin_(["completed", "cancelled"]),
    ).count()
    overdue_tasks = db.session.query(BOSTask).filter(
        BOSTask.business_id == business.id,
        BOSTask.status.notin_(["completed", "cancelled"]),
        BOSTask.due_at.is_not(None),
        BOSTask.due_at < datetime.now(timezone.utc),
    ).count()
    inventory_quantity = db.session.query(func.coalesce(func.sum(INVStockBalance.quantity), 0)).filter_by(
        business_id=business.id
    ).scalar()
    active_automations = db.session.query(AutomationExecution).filter_by(
        business_id=business.id, status="completed"
    ).count()
    failed_executions = db.session.query(AutomationExecution).filter_by(
        business_id=business.id, status="failed"
    ).count()
    kpis = {
        "revenue": {"value": finance["revenue"], "source": "finance_transactions", "period_start": start.isoformat(), "period_end": end.isoformat()},
        "expenses": {"value": finance["expenses"], "source": "finance_transactions", "period_start": start.isoformat(), "period_end": end.isoformat()},
        "net_profit": {"value": finance["net_profit"], "source": "finance_transactions", "period_start": start.isoformat(), "period_end": end.isoformat()},
        "sales_revenue": {"value": str(sales_revenue), "source": "sales_orders", "period_start": start.isoformat(), "period_end": end.isoformat()},
        "customers": {"value": db.session.query(CRMCustomer).filter_by(business_id=business.id).count(), "source": "crm_customers"},
        "active_leads": {"value": db.session.query(CRMLead).filter_by(business_id=business.id).filter(CRMLead.status.notin_(["converted", "lost"])).count(), "source": "crm_leads"},
        "active_employees": {"value": db.session.query(HREmployee).filter_by(business_id=business.id, status="active").count(), "source": "hr_employees"},
        "active_projects": {"value": db.session.query(PMProject).filter_by(business_id=business.id).filter(PMProject.status.notin_(["completed", "cancelled"])).count(), "source": "pm_projects"},
        "inventory_quantity": {"value": str(_decimal(inventory_quantity)), "source": "inv_stock_balances"},
        "active_tasks": {"value": active_tasks, "source": "bos_tasks"},
        "overdue_tasks": {"value": overdue_tasks, "source": "bos_tasks"},
        "completed_executions": {"value": active_automations, "source": "automation_executions"},
        "failed_executions": {"value": failed_executions, "source": "automation_executions"},
    }
    db.session.commit()
    return jsonify(dashboard={
        "business": {
            "id": str(business.id), "name": business.name,
            "industry": business.industry, "location": business.city or business.country_code,
            "currency": business.default_currency,
        },
        "period": {"start": start.isoformat(), "end": end.isoformat(), "basis": "fixed selected or trailing 30-day period"},
        "kpis": kpis,
        "freshness": {"calculated_at": datetime.now(timezone.utc).isoformat(), "status": "calculated_from_authorised_records"},
        "disclaimer": "Metrics are traceable calculations. Forecasts and AI commentary are not actual results.",
    })


@business_intelligence_blueprint.get("/bi/finance")
def finance():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    start, end = _period()
    if not start:
        return _error("VALIDATION_ERROR", "Invalid reporting period", 400)
    return jsonify(finance=_finance(business.id, start, end), period={"start": start.isoformat(), "end": end.isoformat()})


@business_intelligence_blueprint.get("/bi/sales")
def sales():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    start, end = _period()
    if not start:
        return _error("VALIDATION_ERROR", "Invalid reporting period", 400)
    rows = db.session.query(SalesOrder).filter(
        SalesOrder.business_id == business.id,
        SalesOrder.created_at >= start,
        SalesOrder.created_at <= end,
    ).all()
    return jsonify(sales={
        "order_count": len(rows),
        "order_revenue": str(sum((_decimal(r.total_amount) for r in rows), Decimal("0"))),
        "source": "sales_orders",
        "period": {"start": start.isoformat(), "end": end.isoformat()},
    })


@business_intelligence_blueprint.get("/bi/marketing")
def marketing():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    start, end = _period()
    if not start:
        return _error("VALIDATION_ERROR", "Invalid reporting period", 400)
    campaigns = db.session.query(MarketingCampaign).filter(
        MarketingCampaign.business_id == business.id,
        MarketingCampaign.created_at >= start,
        MarketingCampaign.created_at <= end,
    ).all()
    budget = sum((_decimal(r.budget) for r in campaigns), Decimal("0"))
    return jsonify(marketing={
        "campaign_count": len(campaigns),
        "campaign_budget": str(budget),
        "active_campaigns": sum(r.status == "active" for r in campaigns),
        "source": "marketing_campaigns",
        "period": {"start": start.isoformat(), "end": end.isoformat()},
        "calculation_note": "ROI is not shown because no campaign reach, revenue or conversion source exists in the available records.",
    })


@business_intelligence_blueprint.get("/bi/operations")
def operations():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    tasks = db.session.query(BOSTask).filter_by(business_id=business.id).all()
    overdue = sum(r.status not in {"completed", "cancelled"} and r.due_at is not None and r.due_at.replace(
        tzinfo=timezone.utc if r.due_at.tzinfo is None else r.due_at.tzinfo
    ) < datetime.now(timezone.utc) for r in tasks)
    completed = sum(r.status == "completed" for r in tasks)
    return jsonify(operations={
        "total_tasks": len(tasks),
        "completed_tasks": completed,
        "overdue_tasks": overdue,
        "pending_approvals": db.session.query(BOSApproval).filter_by(business_id=business.id, status="pending").count(),
        "source": "bos_tasks/bos_approvals",
    })


@business_intelligence_blueprint.get("/bi/inventory")
def inventory():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    quantities = db.session.query(INVStockBalance).filter_by(business_id=business.id).all()
    return jsonify(inventory={
        "stock_records": len(quantities),
        "total_quantity": str(sum((_decimal(r.quantity) for r in quantities), Decimal("0"))),
        "reserved_quantity": str(sum((_decimal(r.reserved_quantity) for r in quantities), Decimal("0"))),
        "source": "inv_stock_balances",
        "inventory_value": "insufficient_data",
    })


@business_intelligence_blueprint.get("/bi/hr")
def hr():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    employees = db.session.query(HREmployee).filter_by(business_id=business.id).all()
    return jsonify(hr={
        "active_employees": sum(r.status == "active" for r in employees),
        "headcount": len(employees),
        "source": "hr_employees",
        "privacy": "Aggregate counts only; individual performance rankings are not generated.",
    })


@business_intelligence_blueprint.get("/bi/projects")
def projects():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    project_rows = db.session.query(PMProject).filter_by(business_id=business.id).all()
    milestones = db.session.query(PMMilestone).join(PMProject, PMMilestone.project_id == PMProject.id).filter(
        PMProject.business_id == business.id
    ).all()
    overdue = sum(r.status not in {"completed", "cancelled"} and r.due_date is not None and r.due_date.replace(
        tzinfo=timezone.utc if r.due_date.tzinfo is None else r.due_date.tzinfo
    ) < datetime.now(timezone.utc) for r in milestones)
    return jsonify(projects={
        "active_projects": sum(r.status not in {"completed", "cancelled"} for r in project_rows),
        "completed_projects": sum(r.status == "completed" for r in project_rows),
        "overdue_milestones": overdue,
        "source": "pm_projects/pm_milestones",
    })


@business_intelligence_blueprint.get("/bi/governance")
def governance():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    boardroom = db.session.query(Boardroom).filter_by(business_id=business.id, status="active").first()
    if not boardroom:
        return jsonify(governance={"boardroom": "insufficient_data", "source": "boardrooms"})
    return jsonify(governance={
        "board_actions": db.session.query(BoardAction).filter_by(boardroom_id=boardroom.id).count(),
        "overdue_actions": db.session.query(BoardAction).filter(
            BoardAction.boardroom_id == boardroom.id,
            BoardAction.status.notin_(["completed", "verified", "cancelled"]),
            BoardAction.due_at.is_not(None),
            BoardAction.due_at < datetime.now(timezone.utc),
        ).count(),
        "resolutions": db.session.query(BoardResolution).filter_by(boardroom_id=boardroom.id).count(),
        "source": "board_actions/board_resolutions",
    })


@business_intelligence_blueprint.get("/bi/autopilot")
def autopilot():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    executions = db.session.query(AutomationExecution).filter_by(business_id=business.id).all()
    return jsonify(autopilot={
        "executions": len(executions),
        "completed": sum(r.status == "completed" for r in executions),
        "failed": sum(r.status == "failed" for r in executions),
        "awaiting_approval": sum(r.status == "awaiting_approval" for r in executions),
        "source": "automation_executions",
    })


@business_intelligence_blueprint.route("/bi/reports", methods=["GET", "POST"])
def reports():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(BIReport).filter_by(business_id=business.id).order_by(BIReport.created_at.desc()).all()
        return jsonify(reports=[{
            "id": str(r.id), "reference": r.reference, "title": r.title,
            "category": r.category, "status": r.status, "current_version": r.current_version,
        } for r in rows])
    if not isinstance(data, dict):
        return _error("VALIDATION_ERROR", "A JSON object is required", 400)
    reference = str(data.get("reference") or "").strip()[:64]
    title = str(data.get("title") or "").strip()[:180]
    category = str(data.get("category") or "").strip()[:48]
    if not reference or not title or not category:
        return _error("VALIDATION_ERROR", "reference, title and category are required", 400)
    period_start = data.get("period_start")
    period_end = data.get("period_end")
    try:
        start = datetime.fromisoformat(str(period_start).replace("Z", "+00:00"))
        end = datetime.fromisoformat(str(period_end).replace("Z", "+00:00"))
        start = start.replace(tzinfo=timezone.utc) if start.tzinfo is None else start
        end = end.replace(tzinfo=timezone.utc) if end.tzinfo is None else end
    except (TypeError, ValueError):
        return _error("VALIDATION_ERROR", "period_start and period_end must be ISO-8601", 400)
    if end < start:
        return _error("VALIDATION_ERROR", "period_end must not precede period_start", 400)
    filters = data.get("filters", {})
    sources = data.get("data_sources", [])
    if not isinstance(filters, dict) or not isinstance(sources, list):
        return _error("VALIDATION_ERROR", "filters must be an object and data_sources a list", 400)
    row = BIReport(
        business_id=business.id, reference=reference, title=title, category=category,
        period_start=start, period_end=end, filters=filters, data_sources=sources,
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "bi_report_created", "bi_report", row.id)
    db.session.commit()
    return jsonify(report={"id": str(row.id), "reference": row.reference, "status": row.status}), 201


@business_intelligence_blueprint.post("/bi/reports/<report_id>/generate")
def generate_report(report_id):
    data, error = _body()
    if error:
        return error
    rid = _uuid(report_id)
    row = db.session.query(BIReport).filter_by(id=rid).first() if rid else None
    if not row:
        return _error("NOT_FOUND", "Report not found", 404)
    current, business, error = get_authorized_business(row.business_id)
    if error:
        return error
    finance = _finance(business.id, row.period_start, row.period_end)
    now = datetime.now(timezone.utc)
    calculations = {
        "finance": finance,
        "operations": {
            "active_tasks": db.session.query(BOSTask).filter(
                BOSTask.business_id == business.id,
                BOSTask.status.notin_(["completed", "cancelled"]),
            ).count(),
        },
        "projects": db.session.query(PMProject).filter_by(business_id=business.id).count(),
        "customers": db.session.query(CRMCustomer).filter_by(business_id=business.id).count(),
    }
    row.current_version = row.current_version + 1 if row.status == "generated" else 1
    row.status = "generated"
    row.generated_at = now
    row.generated_by_user_id = current.user_id
    version = BIReportVersion(
        report_id=row.id, business_id=business.id, version=row.current_version,
        period_start=row.period_start, period_end=row.period_end,
        filters=row.filters, data_sources=row.data_sources,
        calculations=calculations, data_freshness_at=now,
        generated_by_user_id=current.user_id,
    )
    db.session.add(version)
    log_bos_event(business.id, current.user_id, "bi_report_generated", "bi_report", row.id,
                   new={"version": row.current_version, "status": row.status})
    db.session.commit()
    return jsonify(report={"id": str(row.id), "status": row.status,
                           "version": row.current_version,
                           "calculations": calculations,
                           "data_freshness_at": now.isoformat(),
                           "export_formats": ["none_configured"]})


@business_intelligence_blueprint.get("/bi/reports/<report_id>/history")
def report_history(report_id):
    rid = _uuid(report_id)
    row = db.session.query(BIReport).filter_by(id=rid).first() if rid else None
    if not row:
        return _error("NOT_FOUND", "Report not found", 404)
    current, business, error = get_authorized_business(row.business_id)
    if error:
        return error
    versions = db.session.query(BIReportVersion).filter_by(report_id=row.id).order_by(BIReportVersion.version.desc()).all()
    return jsonify(history=[{
        "version": r.version, "status": r.status,
        "period_start": r.period_start.isoformat(), "period_end": r.period_end.isoformat(),
        "generated_at": r.created_at.isoformat(), "data_freshness_at": r.data_freshness_at.isoformat() if r.data_freshness_at else None,
        "calculations": r.calculations,
    } for r in versions])


@business_intelligence_blueprint.get("/bi/data-sources")
def data_sources():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    _ensure_sources(business.id)
    db.session.commit()
    rows = db.session.query(BIDataSource).filter_by(business_id=business.id).order_by(BIDataSource.code).all()
    return jsonify(data_sources=[{
        "code": r.code, "name": r.name, "source_table": r.source_table,
        "data_category": r.data_category,
        "freshness_at": r.freshness_at.isoformat() if r.freshness_at else None,
        "status": r.status,
    } for r in rows])


@business_intelligence_blueprint.route("/bi/metrics", methods=["GET", "POST"])
def metrics():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(BIMetricDefinition).filter_by(business_id=business.id, status="active").all()
        return jsonify(metrics=[{
            "code": r.code, "name": r.name, "description": r.description,
            "formula": r.formula, "source_tables": r.source_tables,
            "unit": r.unit, "version": r.version,
        } for r in rows])
    code = str(data.get("code") or "").strip().lower()[:64]
    name = str(data.get("name") or "").strip()[:180]
    formula = data.get("formula", {})
    sources = data.get("source_tables", [])
    if not code or not name or not isinstance(formula, dict) or not isinstance(sources, list):
        return _error("VALIDATION_ERROR", "code, name, formula and source_tables are required", 400)
    if db.session.query(BIMetricDefinition).filter_by(business_id=business.id, code=code).first():
        return _error("CONFLICT", "Metric code already exists", 409)
    row = BIMetricDefinition(
        business_id=business.id, code=code, name=name,
        description=str(data.get("description") or "")[:8000] or None,
        formula=formula, source_tables=sources,
        unit=str(data.get("unit") or "count")[:32],
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "bi_metric_created", "bi_metric", row.id)
    db.session.commit()
    return jsonify(metric={"code": row.code, "name": row.name, "version": row.version}), 201


@business_intelligence_blueprint.get("/bi/business-health")
def business_health():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    start, end = _period()
    if not start:
        return _error("VALIDATION_ERROR", "Invalid reporting period", 400)
    finance = _finance(business.id, start, end)
    revenue = _decimal(finance["revenue"])
    expenses = _decimal(finance["expenses"])
    overdue_tasks = db.session.query(BOSTask).filter(
        BOSTask.business_id == business.id,
        BOSTask.status.notin_(["completed", "cancelled"]),
        BOSTask.due_at.is_not(None),
        BOSTask.due_at < datetime.now(timezone.utc),
    ).count()
    failed_executions = db.session.query(AutomationExecution).filter_by(
        business_id=business.id, status="failed"
    ).count()
    missing = []
    indicators = {}
    if finance["status"] == "insufficient_data":
        indicators["financial"] = {"status": "insufficient_data", "score": None}
        missing.append("posted_finance_transactions")
    else:
        score = 100 if revenue >= expenses else max(0, int((revenue / expenses) * 100)) if expenses else 100
        indicators["financial"] = {"status": "healthy" if score >= 80 else "needs_attention", "score": score,
                                   "formula": "100 if revenue >= expenses else revenue/expenses*100",
                                   "source": "finance_transactions"}
    indicators["operations"] = {
        "status": "healthy" if overdue_tasks == 0 else "needs_attention",
        "score": 100 if overdue_tasks == 0 else max(0, 100 - overdue_tasks * 10),
        "formula": "100 - 10 per overdue task, minimum 0",
        "source": "bos_tasks",
    }
    indicators["autopilot"] = {
        "status": "healthy" if failed_executions == 0 else "at_risk",
        "score": 100 if failed_executions == 0 else max(0, 100 - failed_executions * 20),
        "formula": "100 - 20 per failed execution, minimum 0",
        "source": "automation_executions",
    }
    available = [i["score"] for i in indicators.values() if i.get("score") is not None]
    overall_score = round(sum(available) / len(available), 2) if available else None
    if overall_score is None:
        overall_status = "insufficient_data"
    elif overall_score >= 80:
        overall_status = "healthy"
    elif overall_score >= 60:
        overall_status = "needs_attention"
    elif overall_score >= 40:
        overall_status = "at_risk"
    else:
        overall_status = "critical"
    snapshot = BIBusinessHealthSnapshot(
        business_id=business.id, period_start=start, period_end=end,
        overall_status=overall_status, overall_score=overall_score,
        indicators=indicators,
        formula={"method": "equal-weight average of available indicators"},
        missing_data=missing,
    )
    db.session.add(snapshot)
    db.session.commit()
    return jsonify(business_health={
        "overall_status": overall_status,
        "overall_score": overall_score,
        "indicators": indicators,
        "missing_data": missing,
        "formula": {"method": "equal-weight average of available indicator scores",
                    "weights": {"financial": 1, "operations": 1, "autopilot": 1}},
        "period": {"start": start.isoformat(), "end": end.isoformat()},
    })


@business_intelligence_blueprint.post("/bi/forecasts")
def forecast():
    data, error = _body()
    if error:
        return error
    current, business, error = get_authorized_business(data.get("business_id"))
    if error:
        return error
    metric = str(data.get("metric") or "revenue").lower()
    if metric not in {"revenue", "expense"}:
        return _error("VALIDATION_ERROR", "metric must be revenue or expense", 400)
    horizon = str(data.get("horizon") or "next_month").lower()
    if horizon not in {"next_month", "next_quarter"}:
        return _error("VALIDATION_ERROR", "horizon must be next_month or next_quarter", 400)
    now = datetime.now(timezone.utc)
    history_start = now - timedelta(days=180)
    kind = "income" if metric == "revenue" else "expense"
    rows = db.session.query(FinanceTransaction).filter(
        FinanceTransaction.business_id == business.id,
        FinanceTransaction.status == "posted",
        FinanceTransaction.transaction_type == kind,
        FinanceTransaction.transaction_date >= history_start,
        FinanceTransaction.transaction_date <= now,
    ).order_by(FinanceTransaction.transaction_date.asc()).all()
    if len(rows) < 3:
        return jsonify(forecast={
            "status": "insufficient_data",
            "metric": metric,
            "required_historical_records": 3,
            "available_historical_records": len(rows),
            "method": "simple_moving_average",
            "guarantee": "No forecast value was generated.",
            "limitations": ["Insufficient historical data", "Not a guarantee of future performance"],
        })
    monthly = {}
    for row in rows:
        key = (row.transaction_date.year, row.transaction_date.month)
        monthly[key] = monthly.get(key, Decimal("0")) + _decimal(row.amount)
    values = [value for _, value in sorted(monthly.items())]
    if len(values) < 3:
        return jsonify(forecast={
            "status": "insufficient_data",
            "metric": metric,
            "available_months": len(values),
            "method": "simple_moving_average",
            "guarantee": "No forecast value was generated.",
        })
    window = values[-3:]
    forecast_value = sum(window, Decimal("0")) / Decimal(len(window))
    variance = sum((value - forecast_value) ** 2 for value in values) / Decimal(max(len(values), 1))
    spread = variance.sqrt() if variance > 0 else Decimal("0")
    lower = max(Decimal("0"), forecast_value - spread)
    upper = forecast_value + spread
    reference = f"FRC-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    row = BIForecast(
        business_id=business.id, reference=reference, metric_code=metric,
        horizon=horizon, forecast_value=forecast_value,
        lower_estimate=lower, upper_estimate=upper,
        method="simple_moving_average",
        model_version="sma-v1",
        training_period={"start": history_start.isoformat(), "end": now.isoformat()},
        assumptions=["Historical period is representative", "No structural change"],
        limitations=["Simple statistical estimate", "Not a guarantee", "Not seasonally adjusted"],
        source_references=["finance_transactions"],
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.commit()
    return jsonify(forecast={
        "reference": reference, "metric": metric, "horizon": horizon,
        "forecast_value": str(forecast_value.quantize(Decimal("0.0001"))),
        "lower_estimate": str(lower.quantize(Decimal("0.0001"))),
        "upper_estimate": str(upper.quantize(Decimal("0.0001"))),
        "method": "simple_moving_average", "model_version": "sma-v1",
        "training_period": row.training_period,
        "assumptions": row.assumptions, "limitations": row.limitations,
        "source_references": row.source_references,
        "status": "estimate",
    }), 201


@business_intelligence_blueprint.get("/bi/insights")
def insights():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    rows = db.session.query(BIInsight).filter_by(business_id=business.id).order_by(BIInsight.detected_at.desc()).limit(100).all()
    return jsonify(insights=[{
        "reference": r.reference, "category": r.category, "title": r.title,
        "description": r.description, "metric_code": r.metric_code,
        "current_value": str(r.current_value) if r.current_value is not None else None,
        "comparison_value": str(r.comparison_value) if r.comparison_value is not None else None,
        "evidence": r.evidence, "confidence": r.confidence,
        "severity": r.severity, "status": r.status,
    } for r in rows])


@business_intelligence_blueprint.post("/bi/insights/detect")
def detect_insights():
    data, error = _body()
    if error:
        return error
    current, business, error = get_authorized_business(data.get("business_id"))
    if error:
        return error
    start = datetime.now(timezone.utc) - timedelta(days=30)
    now = datetime.now(timezone.utc)
    finance = _finance(business.id, start, now)
    overdue = db.session.query(BOSTask).filter(
        BOSTask.business_id == business.id,
        BOSTask.status.notin_(["completed", "cancelled"]),
        BOSTask.due_at.is_not(None),
        BOSTask.due_at < now,
    ).count()
    created = []
    if overdue:
        reference = f"INS-{now.strftime('%Y%m%d')}-OPS-{uuid.uuid4().hex[:6].upper()}"
        row = BIInsight(
            business_id=business.id, reference=reference, category="operational",
            title="Overdue tasks require review",
            description="The current authorised task register contains overdue operational work.",
            metric_code="overdue_tasks", current_value=overdue,
            evidence={"source": "bos_tasks", "observed_count": overdue},
            confidence="verified", severity="high",
        )
        db.session.add(row)
        created.append(reference)
    if finance["status"] == "verified" and _decimal(finance["expenses"]) > _decimal(finance["revenue"]):
        reference = f"INS-{now.strftime('%Y%m%d')}-FIN-{uuid.uuid4().hex[:6].upper()}"
        row = BIInsight(
            business_id=business.id, reference=reference, category="financial",
            title="Posted expenses exceed posted income",
            description="During the trailing period, posted expenses are greater than posted income.",
            metric_code="net_profit",
            current_value=_decimal(finance["net_profit"]),
            evidence={"source": "finance_transactions", "revenue": finance["revenue"], "expenses": finance["expenses"]},
            confidence="verified", severity="high",
        )
        db.session.add(row)
        created.append(reference)
    log_bos_event(business.id, current.user_id, "bi_insights_detected", "bi_insight", None,
                   metadata={"count": len(created), "references": created})
    db.session.commit()
    return jsonify(insights={"detected": len(created), "references": created})
