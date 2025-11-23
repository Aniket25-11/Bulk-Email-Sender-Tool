import boto3
from botocore.exceptions import ClientError
import os
from dotenv import load_dotenv

load_dotenv()

# SES client
ses = boto3.client(
    'ses',
    region_name=os.getenv('AWS_REGION'),
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
)

def test_ses():
    try:
        # Test 1: Check identity verification
        response = ses.get_identity_verification_attributes(
            Identities=[os.getenv('SES_SOURCE_EMAIL')]
        )
        print("🔍 Identity Status:", response['VerificationAttributes'][os.getenv('SES_SOURCE_EMAIL')]['VerificationStatus'])
        
        # Test 2: Try sending a test email
        response = ses.send_email(
            Source=os.getenv('SES_SOURCE_EMAIL'),
            Destination={
                'ToAddresses': [os.getenv('SES_SOURCE_EMAIL')]  # Send to yourself
            },
            Message={
                'Subject': {'Data': 'SES Test Email'},
                'Body': {'Text': {'Data': 'This is a test email from AWS SES'}}
            }
        )
        print("✅ Test email sent successfully!")
        print("Message ID:", response['MessageId'])
        
    except ClientError as e:
        print("❌ SES Error:", e.response['Error']['Message'])
    except Exception as e:
        print("❌ General Error:", str(e))

if __name__ == "__main__":
    test_ses()