import boto3
import os
from botocore.exceptions import ClientError
import logging

# Set up logging
logger = logging.getLogger(__name__)

def send_templated_email(to_email, subject, html_content):
    """Send email via SES with detailed logging"""
    try:
        print(f"🚀 STARTING EMAIL SEND to: {to_email}")
        print(f"📧 From: {os.getenv('SES_SOURCE_EMAIL')}")
        print(f"🌐 AWS Region: {os.getenv('AWS_REGION')}")
        
        # Create SES client
        ses = boto3.client(
            'ses',
            region_name=os.getenv('AWS_REGION', 'us-east-1'),
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
        )
        
        print(f"📧 Attempting to send email to: {to_email}")
        
        # Send email
        response = ses.send_email(
            Source=os.getenv('SES_SOURCE_EMAIL'),
            Destination={
                'ToAddresses': [to_email]
            },
            Message={
                'Subject': {
                    'Data': subject,
                    'Charset': 'UTF-8'
                },
                'Body': {
                    'Html': {
                        'Data': html_content,
                        'Charset': 'UTF-8'
                    },
                    'Text': {
                        'Data': 'Please use an HTML email client to view this message.',
                        'Charset': 'UTF-8'
                    }
                }
            }
        )
        
        print(f"✅ EMAIL SENT SUCCESSFULLY!")
        print(f"📨 Message ID: {response['MessageId']}")
        print(f"👤 To: {to_email}")
        print(f"📝 Subject: {subject}")
        
        return response
        
    except ClientError as e:
        print(f"❌ AWS SES ERROR: {e.response['Error']['Message']}")
        print(f"🔍 Error Code: {e.response['Error']['Code']}")
        raise
    except Exception as e:
        print(f"❌ UNEXPECTED ERROR: {str(e)}")
        raise