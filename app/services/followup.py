"""Scheduler job for sending follow-up emails to non-responders."""
from datetime import datetime, timedelta
from apscheduler.triggers.interval import IntervalTrigger
from config import Config
from app import db
from app.models import Recipient, EmailLog
from .ses_service import send_templated_email
from jinja2 import Template

def send_followups():
    """Find eligible non-responders and send follow-up emails."""
    cutoff = datetime.utcnow() - timedelta(days=Config.FOLLOWUP_DELAY_DAYS)
    candidates = Recipient.query.filter(
        Recipient.status == 'sent',
        Recipient.sent_at <= cutoff,
        Recipient.followups_sent < Config.MAX_FOLLOWUPS
    ).all()

    for r in candidates:
        campaign = r.campaign
        subject = f"Reminder: {campaign.subject}"
        # Render same email content for follow-up; in real apps you may have separate followup template
        template = Template(campaign.email_content)
        html = template.render(name=r.name, tracking_url=f"{Config.TRACKING_BASE_URL}/{r.tracking_id}", campaign=campaign)
        try:
            resp = send_templated_email(r.email, subject, html)
            r.followups_sent += 1
            log = EmailLog(recipient_id=r.id, email_type='followup', status='sent', ses_message_id=resp.get('MessageId'))
            db.session.add(log)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            log = EmailLog(recipient_id=r.id, email_type='followup', status='failed')
            db.session.add(log)
            db.session.commit()

def init_followup_scheduler(app, scheduler):
    """Initialize APScheduler to run send_followups daily (background)."""
    def job_wrapper():
        with app.app_context():
            send_followups()

    # Run once every 24 hours
    scheduler.add_job(func=job_wrapper, trigger=IntervalTrigger(hours=24), id='followup_job', replace_existing=True)
    scheduler.start()
