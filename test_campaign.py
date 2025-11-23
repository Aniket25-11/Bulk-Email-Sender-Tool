import requests
import json

# Test data for campaign 5
campaign_id = 5

# Add recipient (use your verified email)
recipient_data = {
    "recipients": [
        {"email": "Www.aniketbhojapure@gmail.com", "name": "Aniket Test"}
    ]
}

print("📧 Adding recipient to campaign...")
response = requests.post(
    f'http://localhost:5000/campaigns/{campaign_id}/add_recipients',
    json=recipient_data,
    headers={'Content-Type': 'application/json'}
)

if response.status_code == 201:
    print("✅ Recipient added successfully!")
    print("Response:", response.json())
    
    # Send campaign
    print("🚀 Sending campaign...")
    response = requests.post(f'http://localhost:5000/campaigns/{campaign_id}/send_ui')
    
    if response.status_code == 200:
        print("✅ Campaign sent!")
    else:
        print("❌ Failed to send campaign")
        print("Status:", response.status_code)
        print("Response:", response.text)
else:
    print("❌ Failed to add recipient")
    print("Status:", response.status_code) 
    print("Response:", response.text)