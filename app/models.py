"""SQLAlchemy models for the application with docstrings and comments."""
from . import db
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from flask_login import UserMixin

class Campaign(db.Model):
    """Campaign - stores email templates and metadata."""
    __tablename__ = "campaigns"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    subject = db.Column(db.String(512))
    email_content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default="draft")

    recipients = db.relationship("Recipient", back_populates="campaign", cascade="all, delete-orphan")

class Recipient(db.Model):
    """Recipient - each row represents a single recipient for a campaign."""
    __tablename__ = "recipients"
    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaigns.id"), nullable=False)
    email = db.Column(db.String(320), nullable=False)
    name = db.Column(db.String(255))
    tracking_id = db.Column(db.String(36), nullable=False, unique=True)
    status = db.Column(db.String(50), default="pending")  # pending/sent/responded/bounced/failed
    sent_at = db.Column(db.DateTime, nullable=True)
    followups_sent = db.Column(db.Integer, default=0)

    campaign = db.relationship("Campaign", back_populates="recipients")
    response = db.relationship("Response", back_populates="recipient", uselist=False, cascade="all, delete-orphan")
    logs = db.relationship("EmailLog", back_populates="recipient", cascade="all, delete-orphan")

class Response(db.Model):
    """Response captured from tracking link forms. Unique per recipient."""
    __tablename__ = "responses"
    id = db.Column(db.Integer, primary_key=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey("recipients.id"), nullable=False, unique=True)
    response_data = db.Column(db.Text)
    responded_at = db.Column(db.DateTime, default=datetime.utcnow)
    rating = db.Column(db.Integer, nullable=True)

    recipient = db.relationship("Recipient", back_populates="response")

class EmailLog(db.Model):
    """Log of sent emails for analytics and troubleshooting."""
    __tablename__ = "email_logs"
    id = db.Column(db.Integer, primary_key=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey("recipients.id"), nullable=False)
    email_type = db.Column(db.String(50), nullable=False)  # initial/followup
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), nullable=True)  # sent/failed/delivered/bounced
    ses_message_id = db.Column(db.String(255), nullable=True)

    recipient = db.relationship("Recipient", back_populates="logs")
    
# from flask_login import UserMixin
# from werkzeug.security import generate_password_hash, check_password_hash

class User(db.Model, UserMixin):
    """
    User authentication model.
    Fields:
    - id: primary key
    - email: unique user email
    - password_hash: hashed password
    - role: admin or user (for permission control)
    """
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(320), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default="admin")  # only admins access dashboard

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

