"""
QuicSub Bot Configuration
"""
import os

# Bot Configuration
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
BOT_USERNAME = os.getenv("BOT_USERNAME", "QuicSubBot")

# Admin Configuration
ADMIN_USER_ID = int(os.getenv("ADMIN_USER_ID", "7648364004"))

# VTU Naija API Configuration
VTU_API_KEY = os.getenv("VTU_API_KEY", "YOUR_VTU_NAIJA_API_KEY")
VTU_API_URL = "https://vtunaija.com.ng/api/topup/"

# Web App Configuration (for IP verification)
WEBAPP_HOST = "0.0.0.0"
WEBAPP_PORT = int(os.getenv("WEBAPP_PORT", "5000"))
WEBAPP_URL = os.getenv("WEBAPP_URL", "http://localhost:5000")

# Database Configuration
DATABASE_PATH = "data/quicsub.db"

# Referral Configuration
MIN_REFERRAL_POINTS = 10
MAX_REFERRAL_POINTS = 150
FREQUENT_POINTS = [20, 25, 30]  # Most common point values
FREQUENT_WEIGHT = 70  # 70% chance to get frequent points

# Welcome Bonus Range
MIN_WELCOME_POINTS = 25
MAX_WELCOME_POINTS = 5000

# Exchange Rate (default: 100 coins = N100)
DEFAULT_EXCHANGE_RATE = 1  # 1 coin = 1 Naira

# Withdrawal Configuration
MAX_WITHDRAWALS_PER_DAY = 3
MIN_WITHDRAWAL_AMOUNT = 100
WITHDRAWAL_AMOUNTS = [100, 200, 500, 1000]

# Network IDs for VTU Naija
NETWORK_IDS = {
    "MTN": "1",
    "GLO": "2",
    "9MOBILE": "3",
    "AIRTEL": "4"
}

# Emojis (Premium Animated Emojis - these will fallback to regular emojis if not supported)
EMOJIS = {
    "wave": "👋",
    "gift": "🎁",
    "money": "💰",
    "coin": "🪙",
    "star": "⭐",
    "rocket": "🚀",
    "fire": "🔥",
    "check": "✅",
    "cross": "❌",
    "warning": "⚠️",
    "phone": "📱",
    "link": "🔗",
    "user": "👤",
    "users": "👥",
    "crown": "👑",
    "lock": "🔒",
    "unlock": "🔓",
    "settings": "⚙️",
    "chart": "📊",
    "bell": "🔔",
    "megaphone": "📢",
    "sparkles": "✨",
    "trophy": "🏆",
    "party": "🎉",
    "hourglass": "⏳",
    "lightning": "⚡",
    "green_circle": "🟢",
    "red_circle": "🔴",
    "arrow_right": "➡️",
    "back": "🔙",
    "home": "🏠",
    "dollar": "💵",
    "bank": "🏦",
    "send": "📤",
    "receive": "📥",
    "celebrate": "🥳",
    "sad": "😢",
    "cool": "😎",
    "thinking": "🤔",
    "network": "📶",
    "mtn": "🟡",
    "airtel": "🔴",
    "glo": "🟢",
    "9mobile": "🟢",
    "success": "🎊",
    "loading": "⏳",
    "ban": "🚫",
    "admin": "👨‍💼",
    "code": "🎟️",
    "refresh": "🔄"
}

# Premium Animated Emoji IDs (Telegram Premium)
# These are custom animated emoji IDs - you may need to update with actual IDs
PREMIUM_EMOJIS = {
    "loading_green": "5368324170671202286",  # Green loading animation
    "success_check": "5368324170671202287",  # Success checkmark
    "money_fly": "5368324170671202288",  # Flying money
    "fire_animated": "5368324170671202289",  # Animated fire
    "star_animated": "5368324170671202290",  # Animated star
    "party_animated": "5368324170671202291",  # Party popper
    "rocket_animated": "5368324170671202292",  # Animated rocket
}

# Messages
MESSAGES = {
    "welcome": f"{EMOJIS['wave']} Hey there {{username}}!\n\n{EMOJIS['sparkles']} *Welcome To QuicSub!* {EMOJIS['sparkles']}\n\n{EMOJIS['gift']} Refer friends and earn random points!\n{EMOJIS['money']} Redeem the points for instant airtime!\n\n{EMOJIS['arrow_right']} Tap the button below to continue!",
    
    "join_channels": f"{EMOJIS['bell']} *Join Required Channels*\n\nPlease join all the channels below to continue using the bot:\n\n{{channels}}\n\n{EMOJIS['check']} After joining, tap *Verify* to proceed!",
    
    "verification_failed": f"{EMOJIS['cross']} *Verification Failed!*\n\nYou haven't joined all required channels. Please join them first!",
    
    "verification_success": f"{EMOJIS['check']} *Verification Successful!*\n\nWelcome to QuicSub! {EMOJIS['party']}",
    
    "multiple_account": f"{EMOJIS['ban']} *Multiple Account Detected!*\n\nYou are banned from using this bot.",
    
    "referral_info": f"{EMOJIS['link']} *Your Referral Link:*\n`{{referral_link}}`\n\n{EMOJIS['users']} *Total Referrals:* {{referral_count}}\n\n{EMOJIS['gift']} *How it works:*\n{EMOJIS['arrow_right']} Share your link with friends\n{EMOJIS['arrow_right']} Earn {MIN_REFERRAL_POINTS}c - {MAX_REFERRAL_POINTS}c per referral\n{EMOJIS['arrow_right']} Redeem for instant airtime!",
    
    "balance_info": f"{EMOJIS['coin']} *Your Balance*\n\n{EMOJIS['money']} Available: *{{balance}}c*\n{EMOJIS['chart']} Exchange Rate: *{{rate}}c = ₦{{naira}}*\n\n{EMOJIS['dollar']} Your balance = *₦{{naira_value}}*",
    
    "withdraw_phone": f"{EMOJIS['phone']} *Enter Phone Number*\n\nPlease enter your 11-digit phone number starting with 0:\n\nExample: `08012345678`",
    
    "withdraw_network": f"{EMOJIS['network']} *Select Network*\n\nChoose your mobile network:",
    
    "withdraw_amount": f"{EMOJIS['money']} *Select Withdrawal Amount*\n\n{EMOJIS['coin']} Available Balance: *{{balance}}c*\n\nChoose an amount to withdraw:",
    
    "withdraw_processing": f"{EMOJIS['loading']} *Withdrawal Processing...*\n\n{EMOJIS['phone']} Number: `{{phone}}`\n{EMOJIS['network']} Network: *{{network}}*\n{EMOJIS['money']} Amount: *₦{{amount}}*\n\n⏳ Please wait...",
    
    "withdraw_success": f"{EMOJIS['success']} *Withdrawal Successful!* {EMOJIS['party']}\n\n{EMOJIS['phone']} Number: `{{phone}}`\n{EMOJIS['network']} Network: *{{network}}*\n{EMOJIS['money']} Amount: *₦{{amount}}*\n\n{EMOJIS['check']} Airtime has been sent to your number!",
    
    "withdraw_failed": f"{EMOJIS['cross']} *Withdrawal Failed!*\n\n{{reason}}\n\nPlease try again later or contact support.",
    
    "insufficient_funds": f"{EMOJIS['sad']} *Insufficient Funds!*\n\nYou don't have enough balance for this withdrawal.\n\n{EMOJIS['coin']} Your Balance: *{{balance}}c*\n{EMOJIS['money']} Required: *{{required}}c*\n\n{EMOJIS['gift']} Refer more friends to earn points!",
    
    "withdrawal_limit": f"{EMOJIS['warning']} *Daily Limit Reached!*\n\nYou can only withdraw {MAX_WITHDRAWALS_PER_DAY} times per 24 hours.\n\nPlease try again tomorrow!",
    
    "referral_earned": f"{EMOJIS['party']} *Referral Bonus!*\n\n{EMOJIS['user']} *{{username}}* joined using your referral link!\n\n{EMOJIS['gift']} You've just earned *{{points}}c*! {EMOJIS['sparkles']}",
    
    "maintenance": f"{EMOJIS['settings']} *Maintenance Mode*\n\nThe bot is currently under maintenance. Please try again later!",
    
    "gift_code_success": f"{EMOJIS['gift']} *Gift Code Redeemed!* {EMOJIS['party']}\n\nYou've received *{{amount}}c*!\n\n{EMOJIS['coin']} New Balance: *{{new_balance}}c*",
    
    "gift_code_invalid": f"{EMOJIS['cross']} *Invalid Gift Code!*\n\nThis code doesn't exist or has expired.",
    
    "gift_code_used": f"{EMOJIS['warning']} *Code Already Used!*\n\nYou've already claimed this gift code.",
    
    "gift_code_expired": f"{EMOJIS['warning']} *Code Expired!*\n\nThis gift code has reached its maximum claims.",
    
    "banned": f"{EMOJIS['ban']} *You Are Banned!*\n\nYou have been banned from using this bot.\n\nContact admin for assistance.",
    
    "ip_verify": f"{EMOJIS['lock']} *Verification Required*\n\nPlease click the button below to verify your account:",
}
