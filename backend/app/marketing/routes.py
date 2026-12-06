"""Phase 13 marketing and growth REST APIs."""

import re
import uuid
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..bos.policies import get_authorized_business, log_bos_event
from ..businesses.models import Business
from ..phase12.models import CRMLead
from ..ai.gateway.ai_gateway import AIGateway
from ..ai.gateway.provider_registry import ProviderRegistry
from ..ai.gateway.base_provider import AIRequest, AIProviderError
from .models import (
    MarketingStrategy, MarketResearch, MarketingCompetitor, MarketingCampaign,
    MarketingContentDraft, MarketingWebsite, MarketingLandingPage,
    MarketingLandingSubmission,
)

marketing_blueprint = Blueprint("marketing", __name__)
ai_gateway = AIGateway(ProviderRegistry())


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


def decimal_value(value, field):
    try:
        number = Decimal(str(value or "0"))
    except (InvalidOperation, ValueError):
        return None, f"{field} must be numeric"
    if not number.is_finite() or number < 0:
        return None, f"{field} must be a non-negative number"
    return number, None


def iso(value, field):
    if value in (None, ""):
        return None, None
    if not isinstance(value, str):
        return None, f"{field} must be ISO-8601"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed, None
    except ValueError:
        return None, f"{field} must be ISO-8601"


def slug(value):
    value = re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-")
    return value[:180]


@marketing_blueprint.get("/marketing/dashboard")
def dashboard():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    campaigns = db.session.query(MarketingCampaign).filter_by(business_id=business.id).all()
    return jsonify(dashboard={
        "strategies": db.session.query(MarketingStrategy).filter_by(business_id=business.id).count(),
        "research": db.session.query(MarketResearch).filter_by(business_id=business.id).count(),
        "competitors": db.session.query(MarketingCompetitor).filter_by(business_id=business.id).count(),
        "campaigns": len(campaigns),
        "active_campaigns": sum(row.status == "active" for row in campaigns),
        "content_drafts": db.session.query(MarketingContentDraft).filter_by(business_id=business.id).count(),
        "landing_submissions": db.session.query(MarketingLandingSubmission).filter_by(business_id=business.id).count(),
    })


@marketing_blueprint.route("/marketing/strategies", methods=["GET", "POST"])
def strategies():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(MarketingStrategy).filter_by(business_id=business.id).order_by(MarketingStrategy.created_at.desc()).all()
        return jsonify(strategies=[{"id": str(r.id), "title": r.title, "objective": r.objective,
                                    "target_audience": r.target_audience, "positioning": r.positioning,
                                    "budget": str(r.budget), "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    title, issue = text(data, "title")
    budget, issue2 = decimal_value(data.get("budget", 0), "budget")
    if issue or issue2:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue2}), 400
    row = MarketingStrategy(business_id=business.id, title=title,
                            objective=str(data.get("objective") or "")[:8000] or None,
                            target_audience=str(data.get("target_audience") or "")[:8000] or None,
                            positioning=str(data.get("positioning") or "")[:8000] or None,
                            budget=budget, created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "marketing_strategy_created", "marketing_strategy", row.id)
    db.session.commit()
    return jsonify(strategy={"id": str(row.id), "title": row.title, "status": row.status}), 201


@marketing_blueprint.route("/marketing/research", methods=["GET", "POST"])
def research():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(MarketResearch).filter_by(business_id=business.id).order_by(MarketResearch.created_at.desc()).all()
        return jsonify(research=[{"id": str(r.id), "title": r.title,
                                  "market_segment": r.market_segment, "findings": r.findings,
                                  "source": r.source, "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    title, issue = text(data, "title")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    row = MarketResearch(business_id=business.id, title=title,
                         market_segment=str(data.get("market_segment") or "")[:180] or None,
                         findings=str(data.get("findings") or "")[:8000] or None,
                         source=str(data.get("source") or "")[:180] or None,
                         created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "marketing_research_created", "marketing_research", row.id)
    db.session.commit()
    return jsonify(research={"id": str(row.id), "title": row.title, "status": row.status}), 201


@marketing_blueprint.route("/marketing/competitors", methods=["GET", "POST"])
def competitors():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(MarketingCompetitor).filter_by(business_id=business.id).order_by(MarketingCompetitor.name).all()
        return jsonify(competitors=[{"id": str(r.id), "name": r.name, "website": r.website,
                                     "strengths": r.strengths, "weaknesses": r.weaknesses} for r in rows])
    data, error = body()
    if error:
        return error
    name, issue = text(data, "name")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    if db.session.query(MarketingCompetitor).filter_by(business_id=business.id, name=name).first():
        return jsonify(error={"code": "CONFLICT", "message": "Competitor already exists"}), 409
    row = MarketingCompetitor(business_id=business.id, name=name,
                              website=str(data.get("website") or "")[:255] or None,
                              strengths=str(data.get("strengths") or "")[:8000] or None,
                              weaknesses=str(data.get("weaknesses") or "")[:8000] or None,
                              created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "marketing_competitor_created", "marketing_competitor", row.id)
    db.session.commit()
    return jsonify(competitor={"id": str(row.id), "name": row.name}), 201


@marketing_blueprint.route("/marketing/campaigns", methods=["GET", "POST"])
def campaigns():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(MarketingCampaign).filter_by(business_id=business.id).order_by(MarketingCampaign.created_at.desc()).all()
        return jsonify(campaigns=[{"id": str(r.id), "campaign_number": r.campaign_number,
                                   "name": r.name, "campaign_type": r.campaign_type,
                                   "channel": r.channel, "budget": str(r.budget),
                                   "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    number, issue = text(data, "campaign_number", limit=64)
    name, issue2 = text(data, "name")
    budget, issue3 = decimal_value(data.get("budget", 0), "budget")
    if issue or issue2 or issue3:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue2 or issue3}), 400
    if db.session.query(MarketingCampaign).filter_by(business_id=business.id, campaign_number=number).first():
        return jsonify(error={"code": "CONFLICT", "message": "Campaign number already exists"}), 409
    start, issue4 = iso(data.get("start_at"), "start_at")
    end, issue5 = iso(data.get("end_at"), "end_at")
    if issue4 or issue5 or (start and end and end < start):
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue4 or issue5 or "end_at must not precede start_at"}), 400
    row = MarketingCampaign(business_id=business.id, campaign_number=number, name=name,
                            campaign_type=str(data.get("campaign_type") or "digital")[:32],
                            objective=str(data.get("objective") or "")[:8000] or None,
                            channel=str(data.get("channel") or "website")[:32],
                            budget=budget, start_at=start, end_at=end,
                            created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "marketing_campaign_created", "marketing_campaign", row.id)
    db.session.commit()
    return jsonify(campaign={"id": str(row.id), "campaign_number": row.campaign_number,
                             "name": row.name, "status": row.status}), 201


@marketing_blueprint.post("/marketing/campaigns/<campaign_id>/activate")
def activate_campaign(campaign_id):
    campaign = db.session.get(MarketingCampaign, valid_uuid(campaign_id))
    if not campaign:
        return jsonify(error={"code": "NOT_FOUND", "message": "Campaign not found"}), 404
    current, business, error = get_authorized_business(campaign.business_id, edit=True)
    if error:
        return error
    if campaign.status not in {"draft", "approved"}:
        return jsonify(error={"code": "CONFLICT", "message": "Campaign cannot be activated from its current status"}), 409
    campaign.status = "active"
    log_bos_event(business.id, current.user_id, "marketing_campaign_activated", "marketing_campaign", campaign.id)
    db.session.commit()
    return jsonify(campaign={"id": str(campaign.id), "status": campaign.status})


@marketing_blueprint.route("/marketing/content", methods=["GET", "POST"])
def content_drafts():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(MarketingContentDraft).filter_by(business_id=business.id).order_by(MarketingContentDraft.created_at.desc()).all()
        return jsonify(content=[{"id": str(r.id), "title": r.title, "content_type": r.content_type,
                                 "channel": r.channel, "body": r.body, "status": r.status,
                                 "ai_generated": r.ai_generated} for r in rows])
    data, error = body()
    if error:
        return error
    title, issue = text(data, "title")
    body_text, issue2 = text(data, "body", limit=8000)
    if issue or issue2:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue2}), 400
    campaign_id = valid_uuid(data.get("campaign_id"))
    if campaign_id:
        campaign = db.session.get(MarketingCampaign, campaign_id)
        if not campaign or campaign.business_id != business.id:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Campaign is not in this business"}), 400
    row = MarketingContentDraft(business_id=business.id, campaign_id=campaign_id, title=title,
                                content_type=str(data.get("content_type") or "social_post")[:32],
                                channel=str(data.get("channel") or "social")[:32],
                                body=body_text, ai_generated=data.get("ai_generated", False) is True,
                                created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "marketing_content_created", "marketing_content_draft", row.id)
    db.session.commit()
    return jsonify(content={"id": str(row.id), "title": row.title, "status": row.status}), 201


@marketing_blueprint.post("/marketing/content/generate")
def generate_content():
    data, error = body()
    if error:
        return error
    current, business, error = get_authorized_business(data.get("business_id"), edit=True)
    if error:
        return error
    prompt = str(data.get("prompt") or "").strip()
    if not prompt or len(prompt) > 4000:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "prompt is required and must be at most 4000 characters"}), 400
    try:
        response = ai_gateway.generate("mock", AIRequest(
            prompt=f"Create a concise, ethical marketing content draft for {business.name}. {prompt}",
            model="mock-model",
            system_prompt="You are a marketing assistant. Do not claim that external publishing occurred.",
        ))
    except AIProviderError as exc:
        return jsonify(error={"code": "AI_PROVIDER_UNAVAILABLE", "message": str(exc)}), 503
    return jsonify(generated={"text": response.text, "provider": response.provider,
                              "model": response.model, "published": False})


@marketing_blueprint.route("/marketing/websites", methods=["GET", "POST"])
def websites():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(MarketingWebsite).filter_by(business_id=business.id).order_by(MarketingWebsite.created_at.desc()).all()
        return jsonify(websites=[{"id": str(r.id), "name": r.name, "slug": r.slug,
                                  "domain": r.domain, "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    name, issue = text(data, "name")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    site_slug = slug(data.get("slug") or name)
    if not site_slug:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "slug is required"}), 400
    if db.session.query(MarketingWebsite).filter_by(business_id=business.id, slug=site_slug).first():
        return jsonify(error={"code": "CONFLICT", "message": "Website slug already exists"}), 409
    row = MarketingWebsite(business_id=business.id, name=name, slug=site_slug,
                           domain=str(data.get("domain") or "")[:255] or None,
                           created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "marketing_website_created", "marketing_website", row.id)
    db.session.commit()
    return jsonify(website={"id": str(row.id), "name": row.name, "slug": row.slug,
                            "status": row.status}), 201


@marketing_blueprint.route("/marketing/landing-pages", methods=["GET", "POST"])
def landing_pages():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(MarketingLandingPage).filter_by(business_id=business.id).order_by(MarketingLandingPage.created_at.desc()).all()
        return jsonify(landing_pages=[{"id": str(r.id), "title": r.title, "slug": r.slug,
                                       "headline": r.headline, "body": r.body,
                                       "call_to_action": r.call_to_action,
                                       "status": r.status} for r in rows])
    data, error = body()
    if error:
        return error
    title, issue = text(data, "title")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    page_slug = slug(data.get("slug") or title)
    if not page_slug:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "slug is required"}), 400
    if db.session.query(MarketingLandingPage).filter_by(business_id=business.id, slug=page_slug).first():
        return jsonify(error={"code": "CONFLICT", "message": "Landing page slug already exists"}), 409
    campaign_id = valid_uuid(data.get("campaign_id"))
    if campaign_id:
        campaign = db.session.get(MarketingCampaign, campaign_id)
        if not campaign or campaign.business_id != business.id:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Campaign is not in this business"}), 400
    row = MarketingLandingPage(business_id=business.id, campaign_id=campaign_id, title=title,
                               slug=page_slug, headline=str(data.get("headline") or "")[:255] or None,
                               body=str(data.get("body") or "")[:8000] or None,
                               call_to_action=str(data.get("call_to_action") or "Submit")[:64],
                               created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "marketing_landing_page_created", "marketing_landing_page", row.id)
    db.session.commit()
    return jsonify(landing_page={"id": str(row.id), "title": row.title, "slug": row.slug,
                                 "status": row.status}), 201


@marketing_blueprint.post("/marketing/landing-pages/<landing_id>/publish")
def publish_landing_page(landing_id):
    page = db.session.get(MarketingLandingPage, valid_uuid(landing_id))
    if not page:
        return jsonify(error={"code": "NOT_FOUND", "message": "Landing page not found"}), 404
    current, business, error = get_authorized_business(page.business_id, edit=True)
    if error:
        return error
    page.status = "published"
    log_bos_event(business.id, current.user_id, "marketing_landing_page_published", "marketing_landing_page", page.id)
    db.session.commit()
    return jsonify(landing_page={"id": str(page.id), "slug": page.slug, "status": page.status})


@marketing_blueprint.route("/marketing/public/landing-pages/<slug>", methods=["GET", "POST"])
def public_landing_page(slug):
    # Flask passes slug from the route variable; keep lookup explicit.
    slug_value = request.view_args.get("slug")
    page = db.session.query(MarketingLandingPage).filter_by(slug=slug_value, status="published").first()
    if not page:
        return jsonify(error={"code": "NOT_FOUND", "message": "Landing page not found"}), 404
    if request.method == "GET":
        return jsonify(landing_page={"title": page.title, "headline": page.headline,
                                     "body": page.body, "call_to_action": page.call_to_action,
                                     "slug": page.slug})
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "A JSON object is required"}), 400
    name = str(data.get("name") or "").strip()[:180]
    if not name:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "name is required"}), 400
    email = str(data.get("email") or "").strip()[:320] or None
    phone = str(data.get("phone") or "").strip()[:32] or None
    message = str(data.get("message") or "").strip()[:8000] or None
    submission = MarketingLandingSubmission(landing_page_id=page.id, business_id=page.business_id,
                                            name=name, email=email, phone=phone, message=message)
    db.session.add(submission)
    db.session.flush()
    business = db.session.get(Business, page.business_id)
    if business:
        lead = CRMLead(business_id=page.business_id, name=name, email=email, phone=phone,
                       source="landing_page", status="new",
                       created_by_user_id=business.created_by_user_id)
        db.session.add(lead)
        db.session.flush()
    db.session.commit()
    return jsonify(status="ok", submission_id=str(submission.id)), 201


@marketing_blueprint.get("/marketing/landing-pages/<landing_id>/submissions")
def landing_submissions(landing_id):
    page = db.session.get(MarketingLandingPage, valid_uuid(landing_id))
    if not page:
        return jsonify(error={"code": "NOT_FOUND", "message": "Landing page not found"}), 404
    current, business, error = get_authorized_business(page.business_id)
    if error:
        return error
    rows = db.session.query(MarketingLandingSubmission).filter_by(landing_page_id=page.id).order_by(MarketingLandingSubmission.created_at.desc()).all()
    return jsonify(submissions=[{"id": str(r.id), "name": r.name, "email": r.email,
                                 "phone": r.phone, "message": r.message,
                                 "created_at": r.created_at.isoformat()} for r in rows])
