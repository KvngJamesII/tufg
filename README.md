# 🚀 QuicSub - Telegram Referral & Airtime Bot

QuicSub is a feature-rich Telegram bot that allows users to earn points by referring friends and redeem those points for instant airtime. Built with Python and integrated with VTU Naija API for automatic airtime disbursement.

## ✨ Features

### User Features
- 🔗 **Referral System** - Earn 10-150 coins per referral
- 💰 **Balance Management** - Track earnings in real-time
- 📱 **Instant Withdrawals** - Redeem coins for airtime (MTN, Airtel, GLO, 9Mobile)
- 🎁 **Gift Codes** - Redeem promotional codes for bonus coins
- 🔒 **IP Verification** - Secure anti-multi-account system

### Admin Features
- 📊 **Statistics Dashboard** - Track users, referrals, withdrawals
- 👥 **User Management** - Ban/unban users, modify balances
- 📢 **Broadcast System** - Send announcements to all users
- 🎁 **Gift Code Generator** - Create promotional codes
- 📺 **Channel Management** - Force join channels
- ⚙️ **System Controls** - Maintenance mode, withdrawal toggle
- 💱 **Exchange Rate** - Adjust coin-to-naira conversion

## 📁 Project Structure

```
quicsub-bot/
├── bot.py              # Main Telegram bot
├── config.py           # Configuration settings
├── database.py         # SQLite database handler
├── vtu_api.py          # VTU Naija API integration
├── webapp.py           # Flask web app for IP verification
├── requirements.txt    # Python dependencies
├── README.md           # This file
└── data/               # Database and data files
    ├── quicsub.db      # SQLite database
    └── verified_ips.json
```

## 🛠️ Installation

### Prerequisites
- Python 3.10 or higher
- A Telegram Bot Token (from @BotFather)
- VTU Naija API Key
- A server/VPS with public IP (for web app)

### Step 1: Clone/Download

```bash
cd quicsub-bot
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Configure Settings

Edit `config.py` and update the following:

```python
# Bot Configuration
BOT_TOKEN = "YOUR_BOT_TOKEN"  # Already set
BOT_USERNAME = "QuicSubBot"   # Update with your bot username

# Admin Configuration
ADMIN_USER_ID = 7648364004    # Already set to your ID

# VTU Naija API
VTU_API_KEY = "YOUR_VTU_NAIJA_API_KEY"  # Get from vtunaija.com.ng

# Web App URL (for IP verification)
WEBAPP_URL = "https://your-domain.com"  # Your server's public URL
```

### Step 4: Run the Web App (IP Verification)

The web app must be running on a publicly accessible server for IP verification:

```bash
# Development
python webapp.py

# Production (with Gunicorn)
gunicorn -w 4 -b 0.0.0.0:5000 webapp:app
```

### Step 5: Run the Bot

```bash
python bot.py
```

## 🌐 Deploying the Web App

### Option 1: Using Nginx + Gunicorn

1. Install Nginx:
```bash
sudo apt install nginx
```

2. Create Nginx config `/etc/nginx/sites-available/quicsub`:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

3. Enable site and restart Nginx:
```bash
sudo ln -s /etc/nginx/sites-available/quicsub /etc/nginx/sites-enabled/
sudo systemctl restart nginx
```

4. Run with Gunicorn:
```bash
gunicorn -w 4 -b 127.0.0.1:5000 webapp:app --daemon
```

### Option 2: Using Railway/Render/Heroku

Deploy the web app to a PaaS platform and update `WEBAPP_URL` in config.

## 🔧 Configuration Options

### Exchange Rate
The default exchange rate is 1 (100 coins = ₦100). Admin can change this from the admin panel.

### Withdrawal Amounts
Available withdrawal amounts are defined in `config.py`:
```python
WITHDRAWAL_AMOUNTS = [100, 200, 500, 1000]
```

### Referral Points
Configure referral rewards in `config.py`:
```python
MIN_REFERRAL_POINTS = 10
MAX_REFERRAL_POINTS = 150
FREQUENT_POINTS = [20, 25, 30]  # Most common values (70% chance)
```

## 👑 Admin Commands

When the admin (ID: 7648364004) starts the bot, they see the admin panel with:

| Feature | Description |
|---------|-------------|
| Statistics | View total users, referrals, withdrawals |
| Users | List recent users |
| Ban User | Ban a user by ID |
| Unban User | Unban a user by ID |
| Add Balance | Add coins to a user |
| Remove Balance | Remove coins from a user |
| Create Gift Code | Generate promotional codes |
| Channels | Manage required channels |
| Broadcast | Send message to all users |
| Toggle Maintenance | Enable/disable maintenance mode |
| Toggle Withdrawals | Pause/resume withdrawals |
| Set Exchange Rate | Change coin-to-naira rate |

## 📱 User Flow

1. **Start** → User clicks start (or referral link)
2. **IP Verification** → User verifies via web app
3. **Channel Join** → User joins required channels (if any)
4. **Verification** → Bot verifies channel membership
5. **Menu Access** → User gets main menu buttons

### Menu Options:
- 🔗 **Refer** - Get referral link and stats
- 💰 **Withdraw** - Redeem coins for airtime
- 🪙 **Balance** - Check available balance
- 🎁 **Gift Code** - Redeem promotional codes

## 🔒 Anti-Fraud System

### IP Verification
- Each user must verify through the web app
- IP address is captured and stored
- Multiple accounts from same IP are blocked

### Withdrawal Limits
- Maximum 3 withdrawals per 24 hours
- Minimum withdrawal: ₦100
- Phone number validation (11 digits, starts with 0)

## 📊 Database Schema

### Tables:
- `users` - User accounts and balances
- `referrals` - Referral records and points
- `channels` - Required join channels
- `withdrawals` - Withdrawal history
- `gift_codes` - Promotional codes
- `gift_code_claims` - Code redemption records
- `ip_addresses` - IP verification records
- `settings` - Bot configuration
- `broadcasts` - Broadcast history

## 🚀 Running in Production

### Using PM2 (Recommended)

```bash
# Install PM2
npm install -g pm2

# Start bot
pm2 start bot.py --name quicsub-bot --interpreter python3

# Start web app
pm2 start "gunicorn -w 4 -b 0.0.0.0:5000 webapp:app" --name quicsub-webapp

# Save and enable startup
pm2 save
pm2 startup
```

### Using Systemd

Create `/etc/systemd/system/quicsub-bot.service`:

```ini
[Unit]
Description=QuicSub Telegram Bot
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/quicsub-bot
ExecStart=/usr/bin/python3 bot.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable quicsub-bot
sudo systemctl start quicsub-bot
```

## ⚠️ Important Notes

1. **Keep your bot token secret!** The token in this code should be changed if exposed.

2. **VTU API Key** - Get your API key from vtunaija.com.ng and add funds to your account.

3. **Web App SSL** - For production, use HTTPS (Telegram requires secure connections).

4. **Database Backup** - Regularly backup the `data/quicsub.db` file.

5. **Rate Limits** - The bot includes rate limiting for broadcasts (0.05s delay).

## 🐛 Troubleshooting

### Bot not responding
- Check if the bot token is correct
- Ensure Python dependencies are installed
- Check logs for errors

### Withdrawals failing
- Verify VTU API key is correct
- Check VTU account balance
- Verify phone number format

### Channel verification failing
- Ensure bot is an admin in the channel
- Check channel link format

## 📝 License

This project is provided for educational purposes. Use responsibly and comply with Telegram's Terms of Service.

## 💬 Support

For issues or questions, contact the developer or create an issue in the repository.

---

Made with ❤️ for QuicSub
