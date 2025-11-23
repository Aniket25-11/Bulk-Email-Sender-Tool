"""Routes for tracking links and response capture."""
from flask import Blueprint, render_template, request, abort
from app.models import Recipient, Response
from app import db

bp = Blueprint('track', __name__, template_folder='templates')

@bp.route('/<tracking_id>', methods=['GET'])
def show_form(tracking_id):
    """Show response form to the recipient when they click the tracking link."""
    recipient = Recipient.query.filter_by(tracking_id=tracking_id).first_or_404()
    if recipient.status == 'responded':
        return render_template('already_responded.html', recipient=recipient)
    return render_template('response_form.html', recipient=recipient, campaign=recipient.campaign)

@bp.route('/<tracking_id>/submit', methods=['POST'])
def submit_response(tracking_id):
    """Accept POSTed form data and store it in responses table."""
    recipient = Recipient.query.filter_by(tracking_id=tracking_id).first_or_404()
    if recipient.status == 'responded':
        return render_template('already_responded.html', recipient=recipient)

    message = request.form.get('message', '')
    rating = request.form.get('rating') or None
    try:
        rating_val = int(rating) if rating else None
    except ValueError:
        rating_val = None

    resp = Response(recipient_id=recipient.id, response_data=message, rating=rating_val)
    db.session.add(resp)
    recipient.status = 'responded'
    db.session.commit()
    return render_template('thank_you.html', recipient=recipient)
