"""
app/services/sns_validator.py

Verify AWS SNS message signatures (required in production).

This implements the signature verification logic described by AWS:
https://docs.aws.amazon.com/sns/latest/dg/SendMessageToHttp.verify.signature.html

Dependencies:
 - requests
 - cryptography

Usage:
  from app.services.sns_validator import verify_sns_message
  ok = verify_sns_message(request_json)
"""

import base64
import json
import logging
from urllib.parse import urlparse
import requests
from cryptography import x509
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes

logger = logging.getLogger(__name__)

def _build_string_to_sign(message):
    """
    Build the canonical string to sign depending on the SNS message Type.
    `message` is the JSON object that SNS POSTs to your endpoint (already parsed).
    """
    msg_type = message.get("Type")
    if msg_type == "Notification":
        # Order matters
        fields = [
            ("Message", message.get("Message")),
            ("MessageId", message.get("MessageId")),
            # Subject is optional
        ]
        if "Subject" in message and message.get("Subject") is not None:
            fields.append(("Subject", message.get("Subject")))
        fields.extend([
            ("Timestamp", message.get("Timestamp")),
            ("TopicArn", message.get("TopicArn")),
            ("Type", message.get("Type"))
        ])
    elif msg_type in ("SubscriptionConfirmation", "UnsubscribeConfirmation"):
        fields = [
            ("Message", message.get("Message")),
            ("MessageId", message.get("MessageId")),
            ("SubscribeURL", message.get("SubscribeURL")),
            ("Timestamp", message.get("Timestamp")),
            ("Token", message.get("Token")),
            ("TopicArn", message.get("TopicArn")),
            ("Type", message.get("Type"))
        ]
    else:
        # Unknown type — attempt the Notification ordering as a fallback
        fields = [
            ("Message", message.get("Message")),
            ("MessageId", message.get("MessageId")),
            ("Timestamp", message.get("Timestamp")),
            ("TopicArn", message.get("TopicArn")),
            ("Type", message.get("Type"))
        ]

    # Build string in the required format: "Key\nValue\nKey\nValue\n..."
    pieces = []
    for k, v in fields:
        if v is None:
            v = ""
        pieces.append(f"{k}\n{v}\n")
    string_to_sign = "".join(pieces)
    return string_to_sign

def _download_certificate(cert_url):
    """
    Download the cert at SigningCertURL and return a cryptography.x509.Certificate
    Only allow certificates hosted under AWS domains (basic safe-check).
    """
    parsed = urlparse(cert_url)
    # Basic safety check - cert must be from *.amazonaws.com (or related)
    host = parsed.netloc.lower()
    if not (host.endswith("amazonaws.com") or host.endswith("amazon.com")):
        raise ValueError("SigningCertURL not hosted on AWS domains")

    resp = requests.get(cert_url, timeout=10)
    resp.raise_for_status()
    cert_data = resp.content
    cert = x509.load_pem_x509_certificate(cert_data, default_backend())
    return cert

def verify_sns_message(message_json: dict) -> bool:
    """
    Verify an SNS message.
    - message_json: the JSON payload parsed from the incoming HTTP POST (request.get_json()).
    Returns True if signature verifies, False otherwise.

    Note:
    - This does network IO to fetch the signing cert. Cache certs in production for performance.
    """
    try:
        cert_url = message_json.get("SigningCertURL")
        signature_b64 = message_json.get("Signature")
        if not cert_url or not signature_b64:
            logger.warning("SNS message missing SigningCertURL or Signature")
            return False

        # Build string to sign (exact canonical format)
        string_to_sign = _build_string_to_sign(message_json).encode("utf-8")

        # Download certificate and extract public key
        cert = _download_certificate(cert_url)
        public_key = cert.public_key()

        # Decode signature
        signature = base64.b64decode(signature_b64)

        # Verify signature using RSA SHA1/SHA256 depending on the cert/key (use PKCS1v15 + SHA1 or SHA256)
        # AWS uses SHA1 historically for SNS but modern certs may use SHA256 - try SHA1 then SHA256.
        try:
            public_key.verify(
                signature,
                string_to_sign,
                padding.PKCS1v15(),
                hashes.SHA1()
            )
            return True
        except Exception:
            # try SHA256 as fallback
            try:
                public_key.verify(
                    signature,
                    string_to_sign,
                    padding.PKCS1v15(),
                    hashes.SHA256()
                )
                return True
            except Exception as e:
                logger.exception("SNS signature verification failed: %s", e)
                return False
    except Exception as exc:
        logger.exception("Error verifying SNS message: %s", exc)
        return False
