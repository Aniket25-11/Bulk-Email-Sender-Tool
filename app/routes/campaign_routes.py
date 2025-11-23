"""Routes for campaign creation, recipient upload, and sending emails."""
import csv
from io import TextIOWrapper
from flask import Blueprint, request, jsonify, current_app, render_template, redirect, url_for
from app import db
from app.models import Campaign, Recipient, EmailLog
from app.services.tracker import generate_tracking_id, build_tracking_url
from app.services.ses_service import send_templated_email
from app.services.email_utils import is_valid_email, render_template_string
from datetime import datetime


bp = Blueprint('campaigns', __name__)

@bp.route('/create', methods=['POST'])
def create_campaign():
    """Create a campaign. Expects JSON with name, subject, email_content."""
    data = request.get_json() or {}
    name = data.get('name')
    subject = data.get('subject')
    email_content = data.get('email_content')

    if not name or not email_content:
        return jsonify({'error': 'name and email_content required'}), 400

    campaign = Campaign(name=name, subject=subject, email_content=email_content)
    db.session.add(campaign)
    db.session.commit()
    return jsonify({'campaign_id': campaign.id}), 201

@bp.route('/create_ui', methods=['GET', 'POST'])
def create_campaign_ui():
    """UI version of creating a campaign."""
    if request.method == "POST":
        name = request.form.get("name")
        subject = request.form.get("subject")
        content = request.form.get("email_content")

        if not name or not content:
            return "Name + Content required", 400

        campaign = Campaign(name=name, subject=subject, email_content=content)
        db.session.add(campaign)
        db.session.commit()

        return redirect(url_for('campaigns.campaign_detail', campaign_id=campaign.id))

    return render_template("campaign_create.html")

@bp.route('/<int:campaign_id>', methods=['GET'])
def campaign_detail(campaign_id):
    """Show campaign details, recipients, upload CSV option, send button."""
    campaign = Campaign.query.get_or_404(campaign_id)
    recipients = Recipient.query.filter_by(campaign_id=campaign.id).all()
    return render_template("campaign_detail.html", campaign=campaign, recipients=recipients)

@bp.route('/<int:campaign_id>/upload_csv', methods=['POST'])
def upload_csv(campaign_id):
    """Upload CSV of recipients: columns email,name"""
    file = request.files['file']
    campaign = Campaign.query.get_or_404(campaign_id)

    if not file:
        return "No file uploaded", 400

    # Decode file for reading
    stream = TextIOWrapper(file.stream, encoding='utf-8')
    reader = csv.DictReader(stream)

    added = 0
    for row in reader:
        email = row.get("email")
        name = row.get("name")

        if not email:
            continue

        tracking_id = generate_tracking_id()

        recipient = Recipient(
            campaign_id=campaign.id,
            email=email,
            name=name,
            tracking_id=tracking_id
        )
        db.session.add(recipient)
        added += 1

    db.session.commit()
    return redirect(url_for('campaigns.campaign_detail', campaign_id=campaign.id))

@bp.route('/<int:campaign_id>/add_recipients', methods=['POST'])
def add_recipients(campaign_id):
    """Add recipients to a campaign. Accepts JSON list of {email, name} objects."""
    data = request.get_json() or {}
    recipients = data.get('recipients', [])
    campaign = Campaign.query.get_or_404(campaign_id)

    added = []
    for r in recipients:
        email = r.get('email')
        name = r.get('name')
        if not is_valid_email(email):
            continue
        tracking_id = generate_tracking_id()
        rec = Recipient(campaign_id=campaign.id, email=email, name=name, tracking_id=tracking_id)
        db.session.add(rec)
        db.session.commit()
        added.append({'id': rec.id, 'email': rec.email})
    return jsonify({'added': added}), 201

@bp.route('/<int:campaign_id>/send', methods=['POST'])
def send_campaign(campaign_id):
    """Send emails to all pending recipients of a campaign."""
    campaign = Campaign.query.get_or_404(campaign_id)
    recipients = Recipient.query.filter_by(campaign_id=campaign.id, status='pending').all()
    sent = 0
    for r in recipients:
        tracking_url = build_tracking_url(r.tracking_id)
        html = render_template_string(campaign.email_content, {'name': r.name, 'tracking_url': tracking_url, 'campaign': campaign})
        try:
            resp = send_templated_email(r.email, campaign.subject or '', html)
            r.status = 'sent'
            r.sent_at = datetime.utcnow()
            log = EmailLog(recipient_id=r.id, email_type='initial', status='sent', ses_message_id=resp.get('MessageId'))
            db.session.add(log)
            db.session.commit()
            sent += 1
        except Exception as e:
            db.session.rollback()
            log = EmailLog(recipient_id=r.id, email_type='initial', status='failed')
            db.session.add(log)
            db.session.commit()
    campaign.status = 'sent'
    db.session.commit()
    return jsonify({'sent': sent}), 200

@bp.route('/<int:campaign_id>/send_ui', methods=['POST'])
def send_ui(campaign_id):
    """Send email to all pending recipients via UI button."""
    print(f"🎯 SEND_UI CALLED for campaign {campaign_id}")
    
    campaign = Campaign.query.get_or_404(campaign_id)
    recipients = Recipient.query.filter_by(campaign_id=campaign.id, status='pending').all()
    
    print(f"📋 Found {len(recipients)} pending recipients")
    
    sent = 0
    for r in recipients:
        print(f"📧 Processing recipient: {r.email} (ID: {r.id})")
        
        tracking_url = build_tracking_url(r.tracking_id)
        html = render_template_string(
            campaign.email_content,
            {'name': r.name, 'tracking_url': tracking_url, 'campaign': campaign}
        )
        
        try:
            print(f"🚀 Calling send_templated_email for {r.email}")
            resp = send_templated_email(r.email, campaign.subject, html)
            
            r.status = "sent"
            r.sent_at = datetime.utcnow()

            log = EmailLog(
                recipient_id=r.id,
                email_type="initial",
                status="sent",
                ses_message_id=resp.get("MessageId")
            )
            db.session.add(log)
            db.session.commit()
            sent += 1
            
            print(f"✅ Successfully sent to {r.email}")
            
        except Exception as e:
            print(f"❌ FAILED to send to {r.email}: {str(e)}")
            db.session.rollback()
            log = EmailLog(recipient_id=r.id, email_type="initial", status="failed")
            db.session.add(log)
            db.session.commit()

    print(f"🎉 SEND_UI COMPLETE: {sent} emails sent")
    return redirect(url_for('campaigns.campaign_detail', campaign_id=campaign.id))