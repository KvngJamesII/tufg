"""
QuicSub Web App for IP Verification
Flask web app to capture user IP addresses for anti-multiple-account detection
"""

from flask import Flask, request, redirect, render_template_string, jsonify
import hashlib
import hmac
import time
import json
import os
from urllib.parse import urlencode

app = Flask(__name__)

# Configuration
BOT_TOKEN = "8172543010:AAE5zk6Ti8NnPwide0Ec4MO4Iv6Lah7p3Mg"
SECRET_KEY = hashlib.sha256(BOT_TOKEN.encode()).hexdigest()

# Store for verified IPs (in production, use database)
VERIFIED_IPS_FILE = "data/verified_ips.json"


def load_verified_ips():
    """Load verified IPs from file"""
    if os.path.exists(VERIFIED_IPS_FILE):
        with open(VERIFIED_IPS_FILE, 'r') as f:
            return json.load(f)
    return {}


def save_verified_ips(data):
    """Save verified IPs to file"""
    os.makedirs(os.path.dirname(VERIFIED_IPS_FILE), exist_ok=True)
    with open(VERIFIED_IPS_FILE, 'w') as f:
        json.dump(data, f, indent=2)


def get_client_ip():
    """Get client's real IP address"""
    # Check for forwarded IP (behind proxy/load balancer)
    if request.headers.get('X-Forwarded-For'):
        ip = request.headers.get('X-Forwarded-For').split(',')[0].strip()
    elif request.headers.get('X-Real-IP'):
        ip = request.headers.get('X-Real-IP')
    elif request.headers.get('CF-Connecting-IP'):  # Cloudflare
        ip = request.headers.get('CF-Connecting-IP')
    else:
        ip = request.remote_addr
    return ip


def generate_verification_token(user_id: int, timestamp: int) -> str:
    """Generate a secure verification token"""
    message = f"{user_id}:{timestamp}"
    signature = hmac.new(SECRET_KEY.encode(), message.encode(), hashlib.sha256).hexdigest()[:16]
    return signature


def verify_token(user_id: int, timestamp: int, token: str) -> bool:
    """Verify the token is valid and not expired (30 minutes expiry)"""
    if time.time() - timestamp > 1800:  # 30 minutes
        return False
    expected_token = generate_verification_token(user_id, timestamp)
    return hmac.compare_digest(token, expected_token)


# HTML Templates
VERIFICATION_PAGE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>QuicSub - Verification</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 20px;
            padding: 40px;
            max-width: 400px;
            width: 100%;
            text-align: center;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        }
        .logo {
            font-size: 48px;
            margin-bottom: 20px;
        }
        h1 {
            color: #333;
            margin-bottom: 10px;
            font-size: 24px;
        }
        p {
            color: #666;
            margin-bottom: 30px;
            line-height: 1.6;
        }
        .verify-btn {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 15px 40px;
            font-size: 18px;
            border-radius: 30px;
            cursor: pointer;
            width: 100%;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        .verify-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 30px rgba(102, 126, 234, 0.4);
        }
        .verify-btn:disabled {
            background: #ccc;
            cursor: not-allowed;
            transform: none;
            box-shadow: none;
        }
        .loading {
            display: none;
            margin-top: 20px;
        }
        .loading.show {
            display: block;
        }
        .spinner {
            border: 3px solid #f3f3f3;
            border-top: 3px solid #667eea;
            border-radius: 50%;
            width: 30px;
            height: 30px;
            animation: spin 1s linear infinite;
            margin: 0 auto;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        .success {
            color: #27ae60;
            font-weight: bold;
        }
        .error {
            color: #e74c3c;
            font-weight: bold;
        }
        .info {
            font-size: 12px;
            color: #999;
            margin-top: 20px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="logo">🚀</div>
        <h1>QuicSub Verification</h1>
        <p>Click the button below to verify your account and start earning rewards!</p>
        
        <form id="verifyForm" action="/verify" method="POST">
            <input type="hidden" name="user_id" value="{{ user_id }}">
            <input type="hidden" name="timestamp" value="{{ timestamp }}">
            <input type="hidden" name="token" value="{{ token }}">
            <input type="hidden" name="ref" value="{{ ref }}">
            <button type="submit" class="verify-btn" id="verifyBtn">
                ✅ Verify My Account
            </button>
        </form>
        
        <div class="loading" id="loading">
            <div class="spinner"></div>
            <p style="margin-top: 10px;">Verifying...</p>
        </div>
        
        <p class="info">🔒 Your data is secure and protected</p>
    </div>
    
    <script>
        document.getElementById('verifyForm').addEventListener('submit', function() {
            document.getElementById('verifyBtn').disabled = true;
            document.getElementById('verifyBtn').textContent = 'Verifying...';
            document.getElementById('loading').classList.add('show');
        });
    </script>
</body>
</html>
'''

SUCCESS_PAGE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>QuicSub - Verified!</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #27ae60 0%, #2ecc71 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 20px;
            padding: 40px;
            max-width: 400px;
            width: 100%;
            text-align: center;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        }
        .logo {
            font-size: 64px;
            margin-bottom: 20px;
        }
        h1 {
            color: #27ae60;
            margin-bottom: 10px;
            font-size: 28px;
        }
        p {
            color: #666;
            margin-bottom: 30px;
            line-height: 1.6;
        }
        .back-btn {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 15px 40px;
            font-size: 18px;
            border-radius: 30px;
            cursor: pointer;
            text-decoration: none;
            display: inline-block;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        .back-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 30px rgba(102, 126, 234, 0.4);
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="logo">✅</div>
        <h1>Verification Successful!</h1>
        <p>Your account has been verified. You can now go back to the bot and start earning rewards!</p>
        <a href="https://t.me/{{ bot_username }}" class="back-btn">
            🤖 Back to Bot
        </a>
    </div>
</body>
</html>
'''

ERROR_PAGE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>QuicSub - Error</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 20px;
            padding: 40px;
            max-width: 400px;
            width: 100%;
            text-align: center;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        }
        .logo {
            font-size: 64px;
            margin-bottom: 20px;
        }
        h1 {
            color: #e74c3c;
            margin-bottom: 10px;
            font-size: 28px;
        }
        p {
            color: #666;
            margin-bottom: 30px;
            line-height: 1.6;
        }
        .error-detail {
            background: #fee;
            padding: 15px;
            border-radius: 10px;
            color: #c0392b;
            margin-bottom: 20px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="logo">❌</div>
        <h1>{{ title }}</h1>
        <div class="error-detail">{{ message }}</div>
        <p>Please try again or contact support if the issue persists.</p>
    </div>
</body>
</html>
'''

MULTIPLE_ACCOUNT_PAGE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>QuicSub - Access Denied</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #2c3e50 0%, #1a1a2e 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 20px;
            padding: 40px;
            max-width: 400px;
            width: 100%;
            text-align: center;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        }
        .logo {
            font-size: 64px;
            margin-bottom: 20px;
        }
        h1 {
            color: #e74c3c;
            margin-bottom: 10px;
            font-size: 24px;
        }
        p {
            color: #666;
            margin-bottom: 20px;
            line-height: 1.6;
        }
        .warning-box {
            background: #fff3cd;
            border: 1px solid #ffc107;
            padding: 15px;
            border-radius: 10px;
            color: #856404;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="logo">🚫</div>
        <h1>Multiple Account Detected</h1>
        <p>Our system has detected that you already have an account registered from this device/network.</p>
        <div class="warning-box">
            <strong>⚠️ You are banned from using this bot.</strong><br>
            <small>Multiple accounts are not allowed.</small>
        </div>
    </div>
</body>
</html>
'''


@app.route('/')
def home():
    """Home page"""
    return render_template_string('''
        <!DOCTYPE html>
        <html>
        <head>
            <title>QuicSub</title>
            <meta http-equiv="refresh" content="0;url=https://t.me/QuicSubBot">
        </head>
        <body>
            <p>Redirecting to QuicSub Bot...</p>
        </body>
        </html>
    ''')


@app.route('/start/<int:user_id>')
def start_verification(user_id):
    """Start verification page - generates token and shows verify button"""
    timestamp = int(time.time())
    token = generate_verification_token(user_id, timestamp)
    ref = request.args.get('ref', '')
    
    return render_template_string(
        VERIFICATION_PAGE,
        user_id=user_id,
        timestamp=timestamp,
        token=token,
        ref=ref
    )


@app.route('/verify', methods=['POST'])
def verify():
    """Process verification"""
    user_id = request.form.get('user_id', type=int)
    timestamp = request.form.get('timestamp', type=int)
    token = request.form.get('token', '')
    ref = request.form.get('ref', '')
    
    # Verify token
    if not user_id or not timestamp or not token:
        return render_template_string(
            ERROR_PAGE,
            title="Invalid Request",
            message="Missing required parameters."
        ), 400
    
    if not verify_token(user_id, timestamp, token):
        return render_template_string(
            ERROR_PAGE,
            title="Token Expired",
            message="Your verification link has expired. Please request a new one from the bot."
        ), 400
    
    # Get client IP
    client_ip = get_client_ip()
    
    # Load existing verified IPs
    verified_ips = load_verified_ips()
    
    # Check for multiple accounts
    for existing_user_id, data in verified_ips.items():
        if data.get('ip') == client_ip and str(existing_user_id) != str(user_id):
            # Multiple account detected!
            return render_template_string(MULTIPLE_ACCOUNT_PAGE), 403
    
    # Save verification
    verified_ips[str(user_id)] = {
        'ip': client_ip,
        'verified_at': int(time.time()),
        'ref': ref
    }
    save_verified_ips(verified_ips)
    
    # Return success page
    return render_template_string(
        SUCCESS_PAGE,
        bot_username="QuicSubBot"  # Update with actual bot username
    )


@app.route('/api/check/<int:user_id>')
def check_verification(user_id):
    """API endpoint to check if user is verified"""
    verified_ips = load_verified_ips()
    
    if str(user_id) in verified_ips:
        return jsonify({
            'verified': True,
            'ip': verified_ips[str(user_id)].get('ip'),
            'ref': verified_ips[str(user_id)].get('ref', ''),
            'verified_at': verified_ips[str(user_id)].get('verified_at')
        })
    
    return jsonify({'verified': False})


@app.route('/api/check-ip')
def check_ip():
    """API endpoint to check if IP already exists"""
    client_ip = get_client_ip()
    user_id = request.args.get('user_id', type=int)
    
    verified_ips = load_verified_ips()
    
    for existing_user_id, data in verified_ips.items():
        if data.get('ip') == client_ip and str(existing_user_id) != str(user_id):
            return jsonify({
                'multiple_account': True,
                'ip': client_ip
            })
    
    return jsonify({
        'multiple_account': False,
        'ip': client_ip
    })


@app.route('/api/get-ip')
def get_ip():
    """API endpoint to get client IP"""
    return jsonify({'ip': get_client_ip()})


def generate_verification_url(user_id: int, ref: str = '') -> str:
    """Generate verification URL for a user"""
    from config import WEBAPP_URL
    base_url = f"{WEBAPP_URL}/start/{user_id}"
    if ref:
        base_url += f"?ref={ref}"
    return base_url


if __name__ == '__main__':
    from config import WEBAPP_HOST, WEBAPP_PORT
    
    print(f"Starting QuicSub Web App on {WEBAPP_HOST}:{WEBAPP_PORT}")
    app.run(host=WEBAPP_HOST, port=WEBAPP_PORT, debug=True)
