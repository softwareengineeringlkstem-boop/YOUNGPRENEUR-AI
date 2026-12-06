"""Phase 12 CRM, HR, project and communication REST APIs."""

import uuid
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..bos.policies import get_authorized_business, log_bos_event
from ..bos.models import BOSTask
from .models import (
    CRMLead, CRMCustomer, CRMOpportunity, CRMInteraction,
    HREmployee, HRLeaveRequest, HRVacancy, HRJobApplication,
    PMProject, PMProjectMember, PMMilestone, PMTimeEntry, PMRisk, PMIssue,
    COMConversation, COMConversationMember, COMMessage, COMMeeting,
)

phase12_blueprint = Blueprint("phase12", __name__)


def valid_uuid(value):
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError):
        return None


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify(error={"code": "VALIDATION_ERROR", "message": "A JSON object is required"}), 400)
    if len(request.get_data(cache=True)) > 65536:
        return None, (jsonify(error={"code": "PAYLOAD_TOO_LARGE", "message": "Request body is too large"}), 413)
    return data, None


def text(data, field, limit=180, required=True):
    value = data.get(field)
    if not isinstance(value, str):
        return None, f"{field} must be text"
    value = value.strip()
    if required and not value:
        return None, f"{field} is required"
    if len(value) > limit:
        return None, f"{field} must be at most {limit} characters"
    return value, None


def iso(value, field):
    if not isinstance(value, str) or not value:
        return None, f"{field} is required"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed, None
    except ValueError:
        return None, f"{field} must be ISO-8601"


@phase12_blueprint.get("/crm/dashboard")
def crm_dashboard():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    return jsonify(dashboard={
        "leads": db.session.query(CRMLead).filter_by(business_id=business.id).count(),
        "customers": db.session.query(CRMCustomer).filter_by(business_id=business.id).count(),
        "opportunities": db.session.query(CRMOpportunity).filter_by(business_id=business.id, status="open").count(),
        "interactions": db.session.query(CRMInteraction).filter_by(business_id=business.id).count(),
    })


@phase12_blueprint.route("/crm/leads", methods=["GET", "POST"])
def crm_leads():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(CRMLead).filter_by(business_id=business.id).order_by(CRMLead.created_at.desc()).all()
        return jsonify(leads=[{"id": str(r.id), "name": r.name, "company_name": r.company_name,
                               "email": r.email, "phone": r.phone, "source": r.source,
                               "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    name, issue = text(data, "name")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    row = CRMLead(business_id=business.id, name=name,
                  company_name=str(data.get("company_name") or "")[:180] or None,
                  email=str(data.get("email") or "")[:320] or None,
                  phone=str(data.get("phone") or "")[:32] or None,
                  source=str(data.get("source") or "other")[:32],
                  owner_user_id=valid_uuid(data.get("owner_user_id")),
                  created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "crm_lead_created", "crm_lead", row.id)
    db.session.commit()
    return jsonify(lead={"id": str(row.id), "name": row.name, "status": row.status}), 201


@phase12_blueprint.post("/crm/leads/<lead_id>/convert")
def convert_lead(lead_id):
    row = db.session.get(CRMLead, valid_uuid(lead_id))
    if not row:
        return jsonify(error={"code": "NOT_FOUND", "message": "Lead not found"}), 404
    current, business, error = get_authorized_business(row.business_id, edit=True)
    if error:
        return error
    if row.status == "converted":
        return jsonify(error={"code": "CONFLICT", "message": "Lead has already been converted"}), 409
    customer = CRMCustomer(business_id=business.id, lead_id=row.id, name=row.name,
                           email=row.email, phone=row.phone, created_by_user_id=current.user_id)
    db.session.add(customer)
    db.session.flush()
    row.status = "converted"
    log_bos_event(business.id, current.user_id, "crm_lead_converted", "crm_customer", customer.id,
                  metadata={"lead_id": str(row.id)})
    db.session.commit()
    return jsonify(customer={"id": str(customer.id), "name": customer.name, "status": customer.status}), 201


@phase12_blueprint.route("/crm/customers", methods=["GET", "POST"])
def crm_customers():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(CRMCustomer).filter_by(business_id=business.id).order_by(CRMCustomer.name).all()
        return jsonify(customers=[{"id": str(r.id), "name": r.name, "email": r.email,
                                   "phone": r.phone, "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    name, issue = text(data, "name")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    row = CRMCustomer(business_id=business.id, name=name,
                      email=str(data.get("email") or "")[:320] or None,
                      phone=str(data.get("phone") or "")[:32] or None,
                      created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "crm_customer_created", "crm_customer", row.id)
    db.session.commit()
    return jsonify(customer={"id": str(row.id), "name": row.name, "status": row.status}), 201


@phase12_blueprint.route("/crm/opportunities", methods=["GET", "POST"])
def crm_opportunities():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(CRMOpportunity).filter_by(business_id=business.id).order_by(CRMOpportunity.created_at.desc()).all()
        return jsonify(opportunities=[{"id": str(r.id), "title": r.title, "amount": str(r.amount),
                                       "stage": r.stage, "probability": r.probability,
                                       "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    title, issue = text(data, "title")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    try:
        amount = Decimal(str(data.get("amount", "0")))
    except (InvalidOperation, ValueError):
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "amount must be numeric"}), 400
    if amount < 0 or not amount.is_finite():
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "amount must be a non-negative number"}), 400
    probability = data.get("probability", 0)
    if not isinstance(probability, int) or not 0 <= probability <= 100:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "probability must be 0 through 100"}), 400
    row = CRMOpportunity(business_id=business.id, customer_id=valid_uuid(data.get("customer_id")),
                         title=title, amount=amount,
                         stage=str(data.get("stage") or "qualification")[:32],
                         probability=probability, created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "crm_opportunity_created", "crm_opportunity", row.id)
    db.session.commit()
    return jsonify(opportunity={"id": str(row.id), "title": row.title, "status": row.status}), 201


@phase12_blueprint.route("/crm/interactions", methods=["GET", "POST"])
def crm_interactions():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(CRMInteraction).filter_by(business_id=business.id).order_by(CRMInteraction.created_at.desc()).all()
        return jsonify(interactions=[{"id": str(r.id), "interaction_type": r.interaction_type,
                                      "subject": r.subject, "notes": r.notes,
                                      "created_at": r.created_at.isoformat()} for r in rows])
    data, error = body()
    if error:
        return error
    subject, issue = text(data, "subject")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    row = CRMInteraction(business_id=business.id, customer_id=valid_uuid(data.get("customer_id")),
                         lead_id=valid_uuid(data.get("lead_id")),
                         interaction_type=str(data.get("interaction_type") or "note")[:32],
                         subject=subject, notes=str(data.get("notes") or "")[:8000] or None,
                         created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "crm_interaction_created", "crm_interaction", row.id)
    db.session.commit()
    return jsonify(interaction={"id": str(row.id), "subject": row.subject}), 201


@phase12_blueprint.get("/hr/dashboard")
def hr_dashboard():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    return jsonify(dashboard={
        "employees": db.session.query(HREmployee).filter_by(business_id=business.id, status="active").count(),
        "vacancies": db.session.query(HRVacancy).filter_by(business_id=business.id).count(),
        "applications": db.session.query(HRJobApplication).filter_by(business_id=business.id, status="active").count(),
        "leave_pending": db.session.query(HRLeaveRequest).filter_by(business_id=business.id, status="pending").count(),
    })


@phase12_blueprint.route("/hr/employees", methods=["GET", "POST"])
def hr_employees():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(HREmployee).filter_by(business_id=business.id).order_by(HREmployee.full_name).all()
        return jsonify(employees=[{"id": str(r.id), "employee_number": r.employee_number,
                                   "full_name": r.full_name, "email": r.email,
                                   "job_title": r.job_title, "employment_type": r.employment_type,
                                   "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    number, issue = text(data, "employee_number")
    name, issue2 = text(data, "full_name")
    if issue or issue2:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue2}), 400
    if db.session.query(HREmployee).filter_by(business_id=business.id, employee_number=number).first():
        return jsonify(error={"code": "CONFLICT", "message": "Employee number already exists"}), 409
    row = HREmployee(business_id=business.id, employee_number=number, full_name=name,
                     email=str(data.get("email") or "")[:320] or None,
                     job_title=str(data.get("job_title") or "")[:180] or None,
                     employment_type=str(data.get("employment_type") or "full_time")[:32],
                     user_id=valid_uuid(data.get("user_id")),
                     department_id=valid_uuid(data.get("department_id")),
                     created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "hr_employee_created", "hr_employee", row.id)
    db.session.commit()
    return jsonify(employee={"id": str(row.id), "employee_number": row.employee_number,
                             "full_name": row.full_name, "status": row.status}), 201


@phase12_blueprint.route("/hr/leave", methods=["GET", "POST"])
def hr_leave():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(HRLeaveRequest).filter_by(business_id=business.id).order_by(HRLeaveRequest.created_at.desc()).all()
        return jsonify(leave_requests=[{"id": str(r.id), "employee_id": str(r.employee_id),
                                        "leave_type": r.leave_type, "start_date": r.start_date.isoformat(),
                                        "end_date": r.end_date.isoformat(), "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    employee_id = valid_uuid(data.get("employee_id"))
    employee = db.session.get(HREmployee, employee_id) if employee_id else None
    if not employee or employee.business_id != business.id:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Valid employee is required"}), 400
    start, issue = iso(data.get("start_date"), "start_date")
    end, issue2 = iso(data.get("end_date"), "end_date")
    if issue or issue2 or end < start:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue2 or "end_date must not precede start_date"}), 400
    row = HRLeaveRequest(business_id=business.id, employee_id=employee.id,
                         leave_type=str(data.get("leave_type") or "annual")[:32],
                         start_date=start, end_date=end,
                         reason=str(data.get("reason") or "")[:8000] or None)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "hr_leave_requested", "hr_leave_request", row.id)
    db.session.commit()
    return jsonify(leave_request={"id": str(row.id), "status": row.status}), 201


@phase12_blueprint.route("/hr/recruitment/vacancies", methods=["GET", "POST"])
def hr_vacancies():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(HRVacancy).filter_by(business_id=business.id).order_by(HRVacancy.created_at.desc()).all()
        return jsonify(vacancies=[{"id": str(r.id), "title": r.title, "description": r.description,
                                   "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    title, issue = text(data, "title")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    row = HRVacancy(business_id=business.id, title=title,
                    department_id=valid_uuid(data.get("department_id")),
                    description=str(data.get("description") or "")[:8000] or None,
                    created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "hr_vacancy_created", "hr_vacancy", row.id)
    db.session.commit()
    return jsonify(vacancy={"id": str(row.id), "title": row.title, "status": row.status}), 201


@phase12_blueprint.route("/hr/recruitment/applications", methods=["GET", "POST"])
def hr_applications():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(HRJobApplication).filter_by(business_id=business.id).order_by(HRJobApplication.created_at.desc()).all()
        return jsonify(applications=[{"id": str(r.id), "vacancy_id": str(r.vacancy_id),
                                      "applicant_name": r.applicant_name, "applicant_email": r.applicant_email,
                                      "stage": r.stage, "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    name, issue = text(data, "applicant_name")
    vacancy_id = valid_uuid(data.get("vacancy_id"))
    vacancy = db.session.get(HRVacancy, vacancy_id) if vacancy_id else None
    if issue or not vacancy or vacancy.business_id != business.id:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or "Valid vacancy is required"}), 400
    row = HRJobApplication(business_id=business.id, vacancy_id=vacancy.id,
                           applicant_name=name, applicant_email=str(data.get("applicant_email") or "")[:320] or None)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "hr_application_created", "hr_job_application", row.id)
    db.session.commit()
    return jsonify(application={"id": str(row.id), "stage": row.stage, "status": row.status}), 201


@phase12_blueprint.route("/projects", methods=["GET", "POST"])
def projects():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(PMProject).filter_by(business_id=business.id).order_by(PMProject.created_at.desc()).all()
        return jsonify(projects=[{"id": str(r.id), "code": r.code, "name": r.name,
                                  "description": r.description, "status": r.status,
                                  "start_date": r.start_date.isoformat() if r.start_date else None,
                                  "end_date": r.end_date.isoformat() if r.end_date else None} for r in rows])
    data, error = body()
    if error:
        return error
    code, issue = text(data, "code")
    name, issue2 = text(data, "name")
    if issue or issue2:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue2}), 400
    if db.session.query(PMProject).filter_by(business_id=business.id, code=code).first():
        return jsonify(error={"code": "CONFLICT", "message": "Project code already exists"}), 409
    start = None
    end = None
    if data.get("start_date"):
        start, issue = iso(data["start_date"], "start_date")
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    if data.get("end_date"):
        end, issue = iso(data["end_date"], "end_date")
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    if start and end and end < start:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "end_date must not precede start_date"}), 400
    row = PMProject(business_id=business.id, code=code, name=name,
                    description=str(data.get("description") or "")[:8000] or None,
                    owner_user_id=valid_uuid(data.get("owner_user_id")),
                    start_date=start, end_date=end, created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "pm_project_created", "pm_project", row.id)
    db.session.commit()
    return jsonify(project={"id": str(row.id), "code": row.code, "name": row.name, "status": row.status}), 201


def get_project(project_id):
    row = db.session.get(PMProject, valid_uuid(project_id))
    if not row:
        return None, (jsonify(error={"code": "NOT_FOUND", "message": "Project not found"}), 404)
    return row, None


@phase12_blueprint.post("/projects/<project_id>/members")
def project_members(project_id):
    project, error = get_project(project_id)
    if error:
        return error
    current, business, error = get_authorized_business(project.business_id, edit=True)
    if error:
        return error
    data, error = body()
    if error:
        return error
    user_id = valid_uuid(data.get("user_id"))
    membership = db.session.query(PMProjectMember).filter_by(project_id=project.id, user_id=user_id).first()
    if membership:
        return jsonify(error={"code": "CONFLICT", "message": "User is already a project member"}), 409
    if not user_id:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Valid user_id is required"}), 400
    row = PMProjectMember(project_id=project.id, user_id=user_id,
                          role=str(data.get("role") or "member")[:32])
    db.session.add(row)
    log_bos_event(business.id, current.user_id, "pm_project_member_added", "pm_project", project.id,
                  metadata={"user_id": str(user_id)})
    db.session.commit()
    return jsonify(member={"id": str(row.id), "user_id": str(row.user_id), "role": row.role}), 201


@phase12_blueprint.route("/projects/<project_id>/milestones", methods=["GET", "POST"])
def project_milestones(project_id):
    project, error = get_project(project_id)
    if error:
        return error
    current, business, error = get_authorized_business(project.business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(PMMilestone).filter_by(project_id=project.id).order_by(PMMilestone.created_at.desc()).all()
        return jsonify(milestones=[{"id": str(r.id), "title": r.title,
                                    "due_date": r.due_date.isoformat() if r.due_date else None,
                                    "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    title, issue = text(data, "title")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    due = None
    if data.get("due_date"):
        due, issue = iso(data["due_date"], "due_date")
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    row = PMMilestone(project_id=project.id, title=title, due_date=due)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "pm_milestone_created", "pm_milestone", row.id)
    db.session.commit()
    return jsonify(milestone={"id": str(row.id), "title": row.title, "status": row.status}), 201


@phase12_blueprint.route("/projects/<project_id>/time-entries", methods=["GET", "POST"])
def project_time_entries(project_id):
    project, error = get_project(project_id)
    if error:
        return error
    current, business, error = get_authorized_business(project.business_id)
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(PMTimeEntry).filter_by(project_id=project.id).order_by(PMTimeEntry.work_date.desc()).all()
        return jsonify(time_entries=[{"id": str(r.id), "user_id": str(r.user_id),
                                      "hours": str(r.hours), "work_date": r.work_date.isoformat(),
                                      "description": r.description} for r in rows])
    data, error = body()
    if error:
        return error
    try:
        hours = Decimal(str(data.get("hours")))
    except (InvalidOperation, ValueError):
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "hours must be numeric"}), 400
    if hours <= 0 or hours > 24 or not hours.is_finite():
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "hours must be greater than 0 and at most 24"}), 400
    work_date, issue = iso(data.get("work_date"), "work_date")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    row = PMTimeEntry(project_id=project.id, task_id=valid_uuid(data.get("task_id")),
                      user_id=current.user_id, hours=hours, work_date=work_date,
                      description=str(data.get("description") or "")[:800] or None)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "pm_time_entered", "pm_time_entry", row.id)
    db.session.commit()
    return jsonify(time_entry={"id": str(row.id), "hours": str(row.hours)}), 201


@phase12_blueprint.route("/projects/<project_id>/risks", methods=["GET", "POST"])
def project_risks(project_id):
    project, error = get_project(project_id)
    if error:
        return error
    current, business, error = get_authorized_business(project.business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(PMRisk).filter_by(project_id=project.id).all()
        return jsonify(risks=[{"id": str(r.id), "title": r.title, "severity": r.severity,
                               "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    title, issue = text(data, "title")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    row = PMRisk(project_id=project.id, title=title,
                 description=str(data.get("description") or "")[:8000] or None,
                 severity=str(data.get("severity") or "medium")[:16])
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "pm_risk_created", "pm_risk", row.id)
    db.session.commit()
    return jsonify(risk={"id": str(row.id), "title": row.title, "status": row.status}), 201


@phase12_blueprint.route("/projects/<project_id>/issues", methods=["GET", "POST"])
def project_issues(project_id):
    project, error = get_project(project_id)
    if error:
        return error
    current, business, error = get_authorized_business(project.business_id)
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(PMIssue).filter_by(project_id=project.id).all()
        return jsonify(issues=[{"id": str(r.id), "title": r.title, "priority": r.priority,
                                "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    title, issue = text(data, "title")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    row = PMIssue(project_id=project.id, title=title,
                  description=str(data.get("description") or "")[:8000] or None,
                  priority=str(data.get("priority") or "normal")[:16])
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "pm_issue_created", "pm_issue", row.id)
    db.session.commit()
    return jsonify(issue={"id": str(row.id), "title": row.title, "status": row.status}), 201


@phase12_blueprint.get("/projects/dashboard")
def projects_dashboard():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    project_ids = [r.id for r in db.session.query(PMProject).filter_by(business_id=business.id).all()]
    return jsonify(dashboard={"projects": len(project_ids),
                              "active_projects": db.session.query(PMProject).filter_by(business_id=business.id).filter(PMProject.status.in_(["planning", "active"])).count(),
                              "milestones": db.session.query(PMMilestone).filter(PMMilestone.project_id.in_(project_ids)).count() if project_ids else 0,
                              "open_risks": db.session.query(PMRisk).filter(PMRisk.project_id.in_(project_ids), PMRisk.status == "open").count() if project_ids else 0})


@phase12_blueprint.route("/communication/conversations", methods=["GET", "POST"])
def conversations():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    if request.method == "GET":
        member_conversations = db.session.query(COMConversationMember.conversation_id).filter_by(user_id=current.user_id).subquery()
        rows = db.session.query(COMConversation).filter(
            COMConversation.business_id == business.id,
            COMConversation.id.in_(db.select(member_conversations.c.conversation_id)),
        ).order_by(COMConversation.created_at.desc()).all()
        return jsonify(conversations=[{"id": str(r.id), "title": r.title,
                                       "conversation_type": r.conversation_type,
                                       "created_at": r.created_at.isoformat()} for r in rows])
    data, error = body()
    if error:
        return error
    conversation_type = str(data.get("conversation_type") or "group")[:24]
    row = COMConversation(business_id=business.id,
                          title=str(data.get("title") or "")[:180] or None,
                          conversation_type=conversation_type,
                          department_id=valid_uuid(data.get("department_id")),
                          project_id=valid_uuid(data.get("project_id")),
                          created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    db.session.add(COMConversationMember(conversation_id=row.id, user_id=current.user_id))
    member_ids = data.get("member_user_ids", [])
    if isinstance(member_ids, list):
        for raw in member_ids[:100]:
            uid = valid_uuid(raw)
            if uid and uid != current.user_id:
                db.session.add(COMConversationMember(conversation_id=row.id, user_id=uid))
    log_bos_event(business.id, current.user_id, "communication_conversation_created", "com_conversation", row.id)
    db.session.commit()
    return jsonify(conversation={"id": str(row.id), "title": row.title,
                                 "conversation_type": row.conversation_type}), 201


@phase12_blueprint.route("/communication/conversations/<conversation_id>/messages", methods=["GET", "POST"])
def conversation_messages(conversation_id):
    conversation = db.session.get(COMConversation, valid_uuid(conversation_id))
    if not conversation:
        return jsonify(error={"code": "NOT_FOUND", "message": "Conversation not found"}), 404
    current, business, error = get_authorized_business(conversation.business_id)
    if error:
        return error
    membership = db.session.query(COMConversationMember).filter_by(conversation_id=conversation.id, user_id=current.user_id).first()
    if not membership:
        return jsonify(error={"code": "FORBIDDEN", "message": "Conversation membership is required"}), 403
    if request.method == "GET":
        rows = db.session.query(COMMessage).filter_by(conversation_id=conversation.id).order_by(COMMessage.created_at.asc()).limit(500).all()
        return jsonify(messages=[{"id": str(r.id), "sender_user_id": str(r.sender_user_id),
                                  "content": r.content, "status": r.status,
                                  "created_at": r.created_at.isoformat()} for r in rows])
    data, error = body()
    if error:
        return error
    content, issue = text(data, "content", limit=8000)
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    row = COMMessage(conversation_id=conversation.id, sender_user_id=current.user_id, content=content)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "communication_message_sent", "com_message", row.id)
    db.session.commit()
    return jsonify(message={"id": str(row.id), "content": row.content, "status": row.status}), 201


@phase12_blueprint.route("/communication/meetings", methods=["GET", "POST"])
def meetings():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(COMMeeting).filter_by(business_id=business.id).order_by(COMMeeting.start_at.asc()).all()
        return jsonify(meetings=[{"id": str(r.id), "title": r.title, "start_at": r.start_at.isoformat(),
                                  "end_at": r.end_at.isoformat(), "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    title, issue = text(data, "title")
    start, issue2 = iso(data.get("start_at"), "start_at")
    end, issue3 = iso(data.get("end_at"), "end_at")
    if issue or issue2 or issue3 or end <= start:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue2 or issue3 or "end_at must follow start_at"}), 400
    row = COMMeeting(business_id=business.id, title=title, start_at=start, end_at=end,
                     created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "communication_meeting_created", "com_meeting", row.id)
    db.session.commit()
    return jsonify(meeting={"id": str(row.id), "title": row.title, "status": row.status}), 201


@phase12_blueprint.get("/communication/dashboard")
def communication_dashboard():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    conversation_ids = [r.id for r in db.session.query(COMConversation).filter_by(business_id=business.id).all()]
    return jsonify(dashboard={
        "conversations": len(conversation_ids),
        "messages": db.session.query(COMMessage).filter(COMMessage.conversation_id.in_(conversation_ids)).count() if conversation_ids else 0,
        "meetings": db.session.query(COMMeeting).filter_by(business_id=business.id).count(),
    })
