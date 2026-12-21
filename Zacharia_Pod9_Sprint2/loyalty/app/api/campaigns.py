"""Campaigns blueprint: liability/budget status (F-08) and campaign CRUD."""

from __future__ import annotations

from flask import Blueprint, jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.domain.liability import calculate_campaign_liability
from app.errors import ApiError
from app.extensions import db
from app.models import Campaign
from app.schemas.campaigns import CampaignCreateRequest, CampaignUpdateRequest
from app.schemas.loyalty import parse_json_body

campaigns_bp = Blueprint("campaigns", __name__, url_prefix="/api/v1/campaigns")


@campaigns_bp.get("/<campaign_id>/liability")
def get_campaign_liability(campaign_id: str):
    """Return campaign liability, budget, utilization percentage, and alert flag."""
    result = calculate_campaign_liability(campaign_id)
    return (
        jsonify(
            {
                "liability_inr": result.liability_inr,
                "budget_inr": result.budget_inr,
                "percent_used": result.percent_used,
                "alert": result.alert,
            }
        ),
        200,
    )


@campaigns_bp.post("")
def create_campaign():
    """Create a new promotional campaign."""
    payload = parse_json_body(request)
    req_data = CampaignCreateRequest.model_validate(payload)

    campaign = Campaign(
        campaign_id=req_data.campaign_id,
        budget_inr=req_data.budget_inr,
        alert_threshold_pct=req_data.alert_threshold_pct,
        start_date=req_data.start_date,
        end_date=req_data.end_date,
    )
    try:
        db.session.add(campaign)
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError(
            message="Campaign already exists.",
            status_code=409,
            error="conflict",
            details={"campaign_id": [f"Campaign '{req_data.campaign_id}' already exists."]},
        ) from exc

    return jsonify(campaign.to_dict()), 201


@campaigns_bp.get("")
def list_campaigns():
    """List all promotional campaigns."""
    campaigns = db.session.execute(
        select(Campaign).order_by(Campaign.start_date.desc(), Campaign.campaign_id.asc())
    ).scalars().all()
    return jsonify({"items": [c.to_dict() for c in campaigns]}), 200


@campaigns_bp.get("/<campaign_id>")
def get_campaign(campaign_id: str):
    """Fetch a single campaign definition."""
    campaign = db.session.get(Campaign, campaign_id)
    if campaign is None:
        raise ApiError(
            message="Campaign not found.",
            status_code=404,
            error="not_found",
            details={"campaign_id": [f"Unknown campaign_id '{campaign_id}'."]},
        )
    return jsonify(campaign.to_dict()), 200


@campaigns_bp.put("/<campaign_id>")
def update_campaign(campaign_id: str):
    """Update mutable campaign budget, threshold, or date range."""
    campaign = db.session.get(Campaign, campaign_id)
    if campaign is None:
        raise ApiError(
            message="Campaign not found.",
            status_code=404,
            error="not_found",
            details={"campaign_id": [f"Unknown campaign_id '{campaign_id}'."]},
        )

    payload = parse_json_body(request)
    req_data = CampaignUpdateRequest.model_validate(payload)

    new_start = req_data.start_date if req_data.start_date is not None else campaign.start_date
    new_end = req_data.end_date if req_data.end_date is not None else campaign.end_date
    if new_end < new_start:
        raise ApiError(
            message="Request validation failed.",
            status_code=422,
            error="validation_error",
            details={"end_date": ["end_date must be on or after start_date."]},
        )

    campaign.start_date = new_start
    campaign.end_date = new_end
    if req_data.budget_inr is not None:
        campaign.budget_inr = req_data.budget_inr
    if req_data.alert_threshold_pct is not None:
        campaign.alert_threshold_pct = req_data.alert_threshold_pct

    db.session.commit()
    return jsonify(campaign.to_dict()), 200


@campaigns_bp.delete("/<campaign_id>")
def delete_campaign(campaign_id: str):
    """Delete a campaign when no coupons are attached to it."""
    campaign = db.session.get(Campaign, campaign_id)
    if campaign is None:
        raise ApiError(
            message="Campaign not found.",
            status_code=404,
            error="not_found",
            details={"campaign_id": [f"Unknown campaign_id '{campaign_id}'."]},
        )

    try:
        db.session.delete(campaign)
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError(
            message="Cannot delete campaign with attached coupons.",
            status_code=409,
            error="conflict",
        ) from exc

    return jsonify({"deleted": True, "campaign_id": campaign_id}), 200
