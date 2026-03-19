# store/mpesa.py
import requests
from requests.auth import HTTPBasicAuth
from datetime import datetime
from decouple import config # Or use os.environ

# Use environment variables in production, hardcode for testing below
CONSUMER_KEY = "YOUR_DARAJA_CONSUMER_KEY"
CONSUMER_SECRET = "YOUR_DARAJA_CONSUMER_SECRET"
PASSKEY = "YOUR_DARAJA_PASSKEY" 
SHORTCODE = "174379" # Sandbox Test Shortcode
CALLBACK_URL = "https://your-ngrok-url.ngrok.io/callback/" # Update this later

def get_access_token():
    api_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    r = requests.get(api_url, auth=HTTPBasicAuth(CONSUMER_KEY, CONSUMER_SECRET))
    return r.json().get('access_token')

def stk_push(phone, amount, account_reference, transaction_desc):
    access_token = get_access_token()
    api_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
    
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    password_str = str(SHORTCODE) + PASSKEY + timestamp
    # Note: In production, use base64 encoding for password_str
    
    headers = { "Authorization": "Bearer %s" % access_token }
    
    payload = {
        "BusinessShortCode": SHORTCODE,
        "Password": password_str, # Simplified for tutorial, normally base64
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": amount,
        "PartyA": phone, # Format 2547...
        "PartyB": SHORTCODE,
        "PhoneNumber": phone,
        "CallBackURL": CALLBACK_URL,
        "AccountReference": account_reference,
        "TransactionDesc": transaction_desc
    }
    
    response = requests.post(api_url, json=payload, headers=headers)
    return response.json()