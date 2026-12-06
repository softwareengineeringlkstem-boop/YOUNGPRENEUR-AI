"""Phase 18 monetization and integration APIs."""

import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from ..bos.policies import get_authorized_business, log_bos_event
from ..extensions import db
from .models import (
    SubscriptionPlan, CustomerSubscription, EntitlementGrant, PaymentTransaction,
    PlatformInvoice, AICreditAccount, AICreditLedger, IntegrationConnection,
    MonetizationWebhook,
)

monetization_blueprint = Blueprint("monetization", __name__)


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


def _decimal(value):
    try:
        return Decimal(str(value or 0))
    except (InvalidOperation, ValueError):
        return None


def _grant_plan_entitlements(business_id, subscription, plan):
    for feature_code, limit_value in (plan.entitlements or {}).items():
        limit = limit_value if isinstance(limit_value, int) else None
        db.session.add(EntitlementGrant(
            business_id=business_id,
            feature_code=str(feature_code),
            source="subscription",
            subscription_id=subscription.id,
            limit_value=limit,
        ))
    for feature_code, limit_value in (plan.limits or {}).items():
        existing = db.session.query(EntitlementGrant).filter_by(
            business_id=business_id, feature_code=str(feature_code),
            subscription_id=subscription.id, status="active",
        ).first()
        if not existing:
            db.session.add(EntitlementGrant(
                business_id=business_id,
                feature_code=str(feature_code),
                source="subscription",
                subscription_id=subscription.id,
                limit_value=limit_value if isinstance(limit_value, int) else None,
            ))


@monetization_blueprint.route("/monetization/plans", methods=["GET", "POST"])
def plans():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    if request.method == "GET":
        current, business, error = get_authorized_business(business_id)
        if error:
            return error
        rows = db.session.query(SubscriptionPlan).filter(
            SubscriptionPlan.status != "archived",
            SubscriptionPlan.public_visible.is_(True),
        ).order_by(SubscriptionPlan.price.asc()).all()
        return jsonify(plans=[{
            "id": str(r.id), "code": r.code, "name": r.name,
            "description": r.description, "currency": r.currency,
            "billing_interval": r.billing_interval, "price": str(r.price),
            "trial_days": r.trial_days, "limits": r.limits,
            "entitlements": r.entitlements, "version": r.version,
            "status": r.status,
        } for r in rows])
    current, business, error = get_authorized_business(business_id, edit=True)
    if error:
        return error
    code = str(data.get("code") or "").strip().lower()[:64]
    name = str(data.get("name") or "").strip()[:180]
    if not code or not name:
        return _error("VALIDATION_ERROR", "code and name are required", 400)
    price = _decimal(data.get("price", 0))
    if price is None or price < 0:
        return _error("VALIDATION_ERROR", "price must be a non-negative number", 400)
    currency = str(data.get("currency") or "KES").strip().upper()[:3]
    interval = data.get("billing_interval", "monthly")
    if interval not in {"daily", "weekly", "monthly", "quarterly", "half_yearly", "annually", "custom", "one_time"}:
        return _error("VALIDATION_ERROR", "Invalid billing interval", 400)
    limits = data.get("limits", {})
    entitlements = data.get("entitlements", {})
    if not isinstance(limits, dict) or not isinstance(entitlements, dict):
        return _error("VALIDATION_ERROR", "limits and entitlements must be JSON objects", 400)
    trial_days = data.get("trial_days", 0)
    if not isinstance(trial_days, int) or trial_days < 0 or trial_days > 365:
        return _error("VALIDATION_ERROR", "trial_days must be between 0 and 365", 400)
    existing = db.session.query(SubscriptionPlan).filter_by(code=code).order_by(SubscriptionPlan.version.desc()).first()
    row = SubscriptionPlan(
        code=code, name=name, description=str(data.get("description") or "")[:8000] or None,
        target_segment=str(data.get("target_segment") or "all")[:64],
        currency=currency, billing_interval=interval, price=price,
        trial_days=trial_days,
        status=data.get("status", "draft"),
        public_visible=bool(data.get("public_visible", False)),
        limits=limits, entitlements=entitlements,
        version=(existing.version + 1) if existing else 1,
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "subscription_plan_created", "subscription_plan", row.id)
    db.session.commit()
    return jsonify(plan={"id": str(row.id), "code": row.code, "version": row.version,
                         "status": row.status}), 201


@monetization_blueprint.get("/monetization/plans/compare")
def compare_plans():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    rows = db.session.query(SubscriptionPlan).filter(
        SubscriptionPlan.status == "active",
        SubscriptionPlan.public_visible.is_(True),
    ).order_by(SubscriptionPlan.price.asc()).all()
    return jsonify(plans=[{
        "id": str(r.id), "code": r.code, "name": r.name, "description": r.description,
        "currency": r.currency, "billing_interval": r.billing_interval,
        "price": str(r.price), "trial_days": r.trial_days,
        "limits": r.limits, "entitlements": r.entitlements,
    } for r in rows])


@monetization_blueprint.route("/monetization/subscriptions", methods=["GET", "POST"])
def subscriptions():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(CustomerSubscription).filter_by(business_id=business.id).order_by(
            CustomerSubscription.created_at.desc()
        ).all()
        return jsonify(subscriptions=[{
            "id": str(r.id), "plan_id": str(r.plan_id), "status": r.status,
            "activation_source": r.activation_source,
            "trial_end_at": r.trial_end_at.isoformat() if r.trial_end_at else None,
            "current_period_end": r.current_period_end.isoformat() if r.current_period_end else None,
        } for r in rows])
    plan_id = _uuid(data.get("plan_id"))
    plan = db.session.query(SubscriptionPlan).filter_by(id=plan_id, status="active").first() if plan_id else None
    if not plan:
        return _error("NOT_FOUND", "Active subscription plan not found", 404)
    existing = db.session.query(CustomerSubscription).filter(
        CustomerSubscription.business_id == business.id,
        CustomerSubscription.status.in_(["trialing", "active", "grace_period", "past_due"]),
    ).first()
    if existing:
        return _error("CONFLICT", "The business already has an active subscription", 409)
    now = datetime.now(timezone.utc)
    if plan.trial_days > 0 and bool(data.get("start_trial", True)):
        status = "trialing"
        trial_end = now + timedelta(days=plan.trial_days)
        activation_source = "trial"
    else:
        status = "pending"
        trial_end = None
        activation_source = "payment"
    row = CustomerSubscription(
        business_id=business.id, user_id=current.user_id, plan_id=plan.id,
        status=status, activation_source=activation_source,
        trial_end_at=trial_end,
        current_period_start=now if status == "trialing" else None,
        current_period_end=trial_end,
    )
    db.session.add(row)
    db.session.flush()
    _grant_plan_entitlements(business.id, row, plan)
    log_bos_event(business.id, current.user_id, "customer_subscription_created", "customer_subscription", row.id,
                   new={"status": status, "activation_source": activation_source})
    db.session.commit()
    return jsonify(subscription={"id": str(row.id), "status": row.status,
                                 "activation_source": row.activation_source}), 201


@monetization_blueprint.post("/monetization/subscriptions/<subscription_id>/cancel")
def cancel_subscription(subscription_id):
    data, error = _body()
    if error:
        return error
    sid = _uuid(subscription_id)
    row = db.session.query(CustomerSubscription).filter_by(id=sid).first() if sid else None
    if not row:
        return _error("NOT_FOUND", "Subscription not found", 404)
    current, business, error = get_authorized_business(row.business_id)
    if error:
        return error
    if row.status in {"cancelled", "expired"}:
        return _error("CONFLICT", "Subscription is already cancelled or expired", 409)
    row.status = "cancelled"
    row.cancelled_at = datetime.now(timezone.utc)
    db.session.query(EntitlementGrant).filter_by(subscription_id=row.id, status="active").update(
        {"status": "cancelled"}, synchronize_session=False
    )
    log_bos_event(business.id, current.user_id, "customer_subscription_cancelled", "customer_subscription", row.id)
    db.session.commit()
    return jsonify(subscription={"id": str(row.id), "status": row.status})


@monetization_blueprint.get("/monetization/entitlements/check")
def check_entitlement():
    feature = request.args.get("feature")
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    if not feature:
        return _error("VALIDATION_ERROR", "feature is required", 400)
    now = datetime.now(timezone.utc)
    grants = db.session.query(EntitlementGrant).filter(
        EntitlementGrant.business_id == business.id,
        EntitlementGrant.feature_code == feature,
        EntitlementGrant.status == "active",
        EntitlementGrant.starts_at <= now,
        or_(EntitlementGrant.expires_at.is_(None), EntitlementGrant.expires_at > now),
    ).all()
    available = bool(grants)
    remaining = None
    for grant in grants:
        if grant.limit_value is not None:
            candidate = grant.limit_value - grant.usage_count
            remaining = candidate if remaining is None else max(remaining, candidate)
    if remaining is not None and remaining <= 0:
        available = False
    return jsonify(entitlement={"feature": feature, "available": available,
                                "remaining": remaining,
                                "sources": [grant.source for grant in grants]})


@monetization_blueprint.post("/monetization/entitlements/usage")
def use_entitlement():
    data, error = _body()
    if error:
        return error
    current, business, error = get_authorized_business(data.get("business_id"))
    if error:
        return error
    feature = data.get("feature")
    if not isinstance(feature, str) or not feature:
        return _error("VALIDATION_ERROR", "feature is required", 400)
    amount = data.get("amount", 1)
    if not isinstance(amount, int) or amount < 1:
        return _error("VALIDATION_ERROR", "amount must be a positive integer", 400)
    now = datetime.now(timezone.utc)
    grants = db.session.query(EntitlementGrant).filter(
        EntitlementGrant.business_id == business.id,
        EntitlementGrant.feature_code == feature,
        EntitlementGrant.status == "active",
        EntitlementGrant.starts_at <= now,
        or_(EntitlementGrant.expires_at.is_(None), EntitlementGrant.expires_at > now),
    ).all()
    for grant in grants:
        if grant.limit_value is None:
            grant.usage_count += amount
            db.session.commit()
            return jsonify(entitlement={"feature": feature, "available": True,
                                        "remaining": None})
        remaining = grant.limit_value - grant.usage_count
        if remaining >= amount:
            grant.usage_count += amount
            db.session.commit()
            return jsonify(entitlement={"feature": feature, "available": True,
                                        "remaining": grant.limit_value - grant.usage_count})
    return _error("ENTITLEMENT_LIMIT_REACHED", "This feature allowance is unavailable or exhausted", 403)


@monetization_blueprint.post("/monetization/checkout/session")
def checkout_session():
    data, error = _body()
    if error:
        return error
    current, business, error = get_authorized_business(data.get("business_id"))
    if error:
        return error
    plan_id = _uuid(data.get("plan_id"))
    plan = db.session.query(SubscriptionPlan).filter_by(id=plan_id, status="active").first() if plan_id else None
    if not plan:
        return _error("NOT_FOUND", "Active plan not found", 404)
    provider = str(data.get("provider") or "none").lower()[:32]
    if provider not in {"none", "mpesa", "flutterwave", "paystack", "stripe"}:
        return _error("VALIDATION_ERROR", "Unsupported or unconfigured payment provider", 400)
    configured = False
    import os
    configured = {
        "mpesa": bool(os.getenv("MPESA_CONSUMER_KEY") and os.getenv("MPESA_CONSUMER_SECRET")),
        "flutterwave": bool(os.getenv("FLUTTERWAVE_SECRET_KEY")),
        "paystack": bool(os.getenv("PAYSTACK_SECRET_KEY")),
        "stripe": bool(os.getenv("STRIPE_SECRET_KEY")),
    }.get(provider, False)
    idempotency_key = str(data.get("idempotency_key") or "")[:128].strip()
    if not idempotency_key:
        return _error("VALIDATION_ERROR", "idempotency_key is required", 400)
    existing = db.session.query(PaymentTransaction).filter_by(
        business_id=business.id, idempotency_key=idempotency_key
    ).first()
    if existing:
        return jsonify(payment={
            "id": str(existing.id), "status": existing.status,
            "provider": existing.provider,
            "authoritative_activation": existing.status == "verified",
            "duplicate": True,
        })
    subscription = CustomerSubscription(
        business_id=business.id, user_id=current.user_id, plan_id=plan.id,
        status="pending", activation_source="payment",
    )
    db.session.add(subscription)
    db.session.flush()
    transaction = PaymentTransaction(
        business_id=business.id, user_id=current.user_id,
        subscription_id=subscription.id, plan_id=plan.id,
        provider=provider, idempotency_key=idempotency_key,
        amount=plan.price, currency=plan.currency,
        status="pending",
        metadata_json={
            "configured": configured,
            "provider_adapter": "pending_credentials" if not configured else "configured_unverified",
            "activation_requires_authoritative_verification": True,
        },
    )
    db.session.add(transaction)
    log_bos_event(business.id, current.user_id, "payment_checkout_created", "payment_transaction", transaction.id,
                   metadata={"provider": provider, "configured": configured})
    db.session.commit()
    return jsonify(payment={
        "id": str(transaction.id), "status": transaction.status,
        "provider": provider, "configured": configured,
        "authoritative_activation": False,
        "message": "Provider checkout is pending. The subscription will not activate until authoritative verification succeeds.",
    }), 201


@monetization_blueprint.post("/monetization/payments/<payment_id>/verify")
def verify_payment(payment_id):
    data, error = _body()
    if error:
        return error
    pid = _uuid(payment_id)
    row = db.session.query(PaymentTransaction).filter_by(id=pid).first() if pid else None
    if not row:
        return _error("NOT_FOUND", "Payment transaction not found", 404)
    current, business, error = get_authorized_business(row.business_id, edit=True)
    if error:
        return error
    return _error(
        "PAYMENT_VERIFIER_NOT_IMPLEMENTED",
        "No provider adapter has passed sandbox verification. Subscription activation is blocked.",
        501,
    )


@monetization_blueprint.post("/monetization/ai-credits/grant")
def grant_ai_credits():
    data, error = _body()
    if error:
        return error
    current, business, error = get_authorized_business(data.get("business_id"), edit=True)
    if error:
        return error
    amount = _decimal(data.get("amount"))
    if amount is None or amount <= 0:
        return _error("VALIDATION_ERROR", "amount must be positive", 400)
    user_id = _uuid(data.get("user_id")) or current.user_id
    idempotency_key = str(data.get("idempotency_key") or "")[:128].strip()
    if not idempotency_key:
        return _error("VALIDATION_ERROR", "idempotency_key is required", 400)
    existing = db.session.query(AICreditLedger).filter_by(idempotency_key=idempotency_key).first()
    if existing:
        return jsonify(credit={"duplicate": True, "balance": str(db.session.get(AICreditAccount, existing.account_id).balance)})
    account = db.session.query(AICreditAccount).filter_by(
        business_id=business.id, user_id=user_id
    ).first()
    if not account:
        account = AICreditAccount(business_id=business.id, user_id=user_id, balance=0)
        db.session.add(account)
        db.session.flush()
    account.balance = Decimal(str(account.balance)) + amount
    db.session.add(AICreditLedger(
        account_id=account.id, business_id=business.id, user_id=user_id,
        direction="credit", amount=amount,
        reason=str(data.get("reason") or "Administrative credit grant")[:180],
        source=str(data.get("source") or "admin")[:32],
        idempotency_key=idempotency_key,
    ))
    log_bos_event(business.id, current.user_id, "ai_credits_granted", "ai_credit_account", account.id,
                   metadata={"amount": str(amount), "source": str(data.get("source") or "admin")})
    db.session.commit()
    return jsonify(credit={"balance": str(account.balance)}), 201


@monetization_blueprint.post("/monetization/ai-credits/consume")
def consume_ai_credits():
    data, error = _body()
    if error:
        return error
    current, business, error = get_authorized_business(data.get("business_id"))
    if error:
        return error
    amount = _decimal(data.get("amount"))
    if amount is None or amount <= 0:
        return _error("VALIDATION_ERROR", "amount must be positive", 400)
    idempotency_key = str(data.get("idempotency_key") or "")[:128].strip()
    if not idempotency_key:
        return _error("VALIDATION_ERROR", "idempotency_key is required", 400)
    existing = db.session.query(AICreditLedger).filter_by(idempotency_key=idempotency_key).first()
    if existing:
        account = db.session.get(AICreditAccount, existing.account_id)
        return jsonify(credit={"duplicate": True, "balance": str(account.balance)})
    account = db.session.query(AICreditAccount).filter_by(
        business_id=business.id, user_id=current.user_id
    ).first()
    balance = Decimal(str(account.balance)) if account else Decimal("0")
    if balance < amount:
        return _error("INSUFFICIENT_AI_CREDITS", "The AI credit balance is insufficient", 402)
    if not account:
        account = AICreditAccount(business_id=business.id, user_id=current.user_id, balance=0)
        db.session.add(account)
        db.session.flush()
    account.balance = balance - amount
    db.session.add(AICreditLedger(
        account_id=account.id, business_id=business.id, user_id=current.user_id,
        direction="debit", amount=amount,
        reason=str(data.get("reason") or "AI usage deduction")[:180],
        source="usage", idempotency_key=idempotency_key,
    ))
    db.session.commit()
    return jsonify(credit={"balance": str(account.balance)}), 201


@monetization_blueprint.route("/monetization/integrations", methods=["GET", "POST"])
def integrations():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(IntegrationConnection).filter_by(business_id=business.id).all()
        return jsonify(integrations=[{
            "id": str(r.id), "provider": r.provider, "display_name": r.display_name,
            "status": r.status, "credential_configured": bool(r.credential_fingerprint),
            "last_tested_at": r.last_tested_at.isoformat() if r.last_tested_at else None,
            "last_error": r.last_error,
        } for r in rows])
    provider = str(data.get("provider") or "").strip().lower()[:64]
    name = str(data.get("display_name") or provider).strip()[:180]
    if not provider:
        return _error("VALIDATION_ERROR", "provider is required", 400)
    if provider not in {"google", "microsoft", "stripe", "paystack", "flutterwave", "mpesa", "custom"}:
        return _error("VALIDATION_ERROR", "Unsupported provider catalogue entry", 400)
    secret = str(data.get("credential_secret") or "")
    if secret:
        fingerprint = hashlib.sha256(secret.encode("utf-8")).hexdigest()
    else:
        fingerprint = None
    existing = db.session.query(IntegrationConnection).filter_by(
        business_id=business.id, provider=provider
    ).first()
    if existing:
        existing.display_name = name
        existing.credential_fingerprint = fingerprint or existing.credential_fingerprint
        existing.scopes = data.get("scopes", []) if isinstance(data.get("scopes", []), list) else []
        existing.status = "configured" if existing.credential_fingerprint else "configured_no_secret"
        row = existing
    else:
        row = IntegrationConnection(
            business_id=business.id, provider=provider, display_name=name,
            credential_fingerprint=fingerprint,
            scopes=data.get("scopes", []) if isinstance(data.get("scopes", []), list) else [],
            status="configured" if fingerprint else "configured_no_secret",
            created_by_user_id=current.user_id,
        )
        db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "integration_connection_configured", "integration_connection", row.id,
                   metadata={"provider": provider, "credential_secret_stored": False})
    db.session.commit()
    return jsonify(integration={"id": str(row.id), "provider": row.provider,
                               "status": row.status,
                               "credential_configured": bool(row.credential_fingerprint)}), 201


@monetization_blueprint.route("/monetization/webhooks", methods=["GET", "POST"])
def webhooks():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(MonetizationWebhook).filter_by(business_id=business.id).all()
        return jsonify(webhooks=[{
            "id": str(r.id), "name": r.name, "url": r.url,
            "status": r.status,
        } for r in rows])
    name = str(data.get("name") or "").strip()[:180]
    url = str(data.get("url") or "").strip()[:2048]
    secret = str(data.get("secret") or "")
    if not name or not url or not secret:
        return _error("VALIDATION_ERROR", "name, url and secret are required", 400)
    if not url.startswith("https://") and request.host != "localhost":
        return _error("VALIDATION_ERROR", "Webhook URLs must use HTTPS", 400)
    fingerprint = hashlib.sha256(secret.encode("utf-8")).hexdigest()
    row = MonetizationWebhook(
        business_id=business.id, name=name, url=url,
        secret_fingerprint=fingerprint, created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "monetization_webhook_created", "monetization_webhook", row.id,
                   metadata={"secret_stored": False})
    db.session.commit()
    return jsonify(webhook={"id": str(row.id), "name": row.name,
                            "status": row.status,
                            "secret_fingerprint": row.secret_fingerprint}), 201
