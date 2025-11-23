"""Simple dashboard routes that return HTML pages and JSON stats for charts."""
from flask import Blueprint, render_template, jsonify
from app.models import Campaign, Recipient
from app import db
from flask_login import login_required  # <-- This import is already there (good!)

bp = Blueprint('dashboard', __name__, template_folder='templates')

@bp.route('/', methods=['GET'])
@login_required  # <-- ADD THIS LINE to protect the home route
def home():
    campaigns = Campaign.query.order_by(Campaign.created_at.desc()).all()
    return render_template('dashboard.html', campaigns=campaigns)

@bp.route('/stats/<int:campaign_id>', methods=['GET'])
@login_required  # <-- ADD THIS LINE to protect the stats route too
def stats(campaign_id):
    total = Recipient.query.filter_by(campaign_id=campaign_id).count()
    sent = Recipient.query.filter_by(campaign_id=campaign_id, status='sent').count()
    responded = Recipient.query.filter_by(campaign_id=campaign_id, status='responded').count()
    return jsonify({
        'campaign_id': campaign_id,
        'total': total,
        'sent': sent,
        'responded': responded,
        'response_rate': (responded / total * 100) if total else 0
    })
