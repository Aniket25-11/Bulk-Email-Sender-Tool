"""
app/routes/ses_routes.py

Secure SNS webhook handler with signature verification and idempotency protections.
"""

from flask import Blueprint, request, current_app, jsonify
import json
import requests
from app import db
from app.models import Recipient, EmailLog
from app.services.sns_validator import verify_sns_message

bp = Blueprint('ses', __name__)

def _log_exists(ses_message_id: str, email_type: str) -> bool:
    """
    Idempotency guard: returns True if a log with same ses_message_id & email_type already exists.
    If ses_message_id is None, fallback to False (cannot ensure idempotency).
    """
    if not ses_message_id:
        return False
    existing = EmailLog.query.filter_by(ses_message_id=ses_message_id, email_type=email_type).first()
    return existing is not None

@bp.route('/sns', methods=['POST'])
def sns_handler():
    """
    Handle SNS notifications from AWS SES, with signature verification and idempotency checks.
    """
    try:
        data = request.get_json(force=True)
    except Exception:
        current_app.logger.exception("Invalid JSON SNS payload")
        return jsonify({"error": "invalid json"}), 400

    # Verify signature — reject if invalid
    try:
        ok = verify_sns_message(data)
    except Exception as e:
        current_app.logger.exception("SNS verification error: %s", e)
        ok = False

    if not ok:
        current_app.logger.warning("SNS message signature invalid — rejecting")
        return jsonify({"error": "signature verification failed"}), 403

    msg_type = data.get('Type')
    current_app.logger.info("Verified SNS message received, Type=%s", msg_type)

    # Auto-confirm SubscriptionConfirmation with a GET to SubscribeURL (safe only after verification)
    if msg_type == 'SubscriptionConfirmation':
        subscribe_url = data.get('SubscribeURL')
        if subscribe_url:
            try:
                resp = requests.get(subscribe_url, timeout=10)
                if resp.status_code == 200:
                    return jsonify({"status": "subscribed"}), 200
                else:
                    return jsonify({"status": "subscribe_failed"}), 500
            except Exception:
                current_app.logger.exception("Failed to confirm SNS subscription")
                return jsonify({"status": "subscribe_failed"}), 500
        return jsonify({"status": "no_subscribe_url"}), 400

    if msg_type == 'Notification':
        raw_msg = data.get('Message')
        try:
            msg = json.loads(raw_msg)
        except Exception:
            msg = raw_msg if isinstance(raw_msg, dict) else {}

        # Try to capture messageId from the 'mail' envelope (SES sets this)
        mail = msg.get('mail') or {}
        message_id = mail.get('messageId') or msg.get('mail', {}).get('messageId') or data.get('MessageId')

        # Handle bounce
        bounce = msg.get('bounce')
        if bounce:
            bounced_recipients = bounce.get('bouncedRecipients', [])
            for b in bounced_recipients:
                email = b.get('emailAddress')
                recipient = None
                if email:
                    recipient = Recipient.query.filter_by(email=email).first()

                # fallback: search by EmailLog using message_id
                if not recipient and message_id:
                    log = EmailLog.query.filter_by(ses_message_id=message_id).first()
                    if log:
                        recipient = Recipient.query.get(log.recipient_id)

                if recipient:
                    # Idempotency: do not insert duplicate bounce log if one already exists for this messageId
                    if _log_exists(message_id, 'bounce'):
                        current_app.logger.info("Duplicate bounce notification for messageId=%s skipped", message_id)
                        continue

                    recipient.status = 'bounced'
                    db.session.add(recipient)
                    log = EmailLog(recipient_id=recipient.id, email_type='bounce', status='bounced', ses_message_id=message_id)
                    db.session.add(log)
                    current_app.logger.info("Marked recipient %s as bounced", recipient.email)

            db.session.commit()
            return jsonify({"status": "bounce_processed"}), 200

        # Handle complaint
        complaint = msg.get('complaint')
        if complaint:
            complained_recipients = complaint.get('complainedRecipients', [])
            for c in complained_recipients:
                email = c.get('emailAddress')
                recipient = None
                if email:
                    recipient = Recipient.query.filter_by(email=email).first()

                if not recipient and message_id:
                    log = EmailLog.query.filter_by(ses_message_id=message_id).first()
                    if log:
                        recipient = Recipient.query.get(log.recipient_id)

                if recipient:
                    if _log_exists(message_id, 'complaint'):
                        current_app.logger.info("Duplicate complaint notification for messageId=%s skipped", message_id)
                        continue

                    recipient.status = 'complaint'
                    db.session.add(recipient)
                    log = EmailLog(recipient_id=recipient.id, email_type='complaint', status='complaint', ses_message_id=message_id)
                    db.session.add(log)
                    current_app.logger.info("Marked recipient %s as complaint", recipient.email)

            db.session.commit()
            return jsonify({"status": "complaint_processed"}), 200

        # Handle delivery
        delivery = msg.get('delivery')
        if delivery:
            recipients = delivery.get('recipients', [])
            for email in recipients:
                recipient = Recipient.query.filter_by(email=email).first()
                if recipient:
                    if _log_exists(message_id, 'delivery'):
                        current_app.logger.info("Duplicate delivery notification for messageId=%s skipped", message_id)
                        continue

                    log = EmailLog(recipient_id=recipient.id, email_type='delivery', status='delivered', ses_message_id=message_id)
                    db.session.add(log)
            db.session.commit()
            return jsonify({"status": "delivery_processed"}), 200

        current_app.logger.warning("SNS Notification with unknown payload: %s", msg)
        return jsonify({"status": "ignored_unknown"}), 200

    return jsonify({"status": "ignored"}), 200
