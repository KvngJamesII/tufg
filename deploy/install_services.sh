#!/bin/bash

# QuicSub Bot - Install Systemd Services
# Run with sudo

echo "Installing QuicSub systemd services..."

# Create bot service
cat > /etc/systemd/system/quicsub-bot.service << 'EOF'
[Unit]
Description=QuicSub Telegram Bot
After=network.target

[Service]
Type=simple
User=ubuntu
Group=ubuntu
WorkingDirectory=/opt/quicsub
Environment="PATH=/opt/quicsub/venv/bin"
ExecStart=/opt/quicsub/venv/bin/python bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Create webapp service
cat > /etc/systemd/system/quicsub-webapp.service << 'EOF'
[Unit]
Description=QuicSub Web App (IP Verification)
After=network.target

[Service]
Type=simple
User=ubuntu
Group=ubuntu
WorkingDirectory=/opt/quicsub
Environment="PATH=/opt/quicsub/venv/bin"
ExecStart=/opt/quicsub/venv/bin/gunicorn -w 4 -b 127.0.0.1:5000 webapp:app
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd
systemctl daemon-reload

# Enable services
systemctl enable quicsub-bot
systemctl enable quicsub-webapp

# Start services
systemctl start quicsub-bot
systemctl start quicsub-webapp

echo "Services installed and started!"
echo ""
echo "Useful commands:"
echo "  sudo systemctl status quicsub-bot      - Check bot status"
echo "  sudo systemctl status quicsub-webapp   - Check webapp status"
echo "  sudo journalctl -u quicsub-bot -f      - View bot logs"
echo "  sudo journalctl -u quicsub-webapp -f   - View webapp logs"
echo "  sudo systemctl restart quicsub-bot     - Restart bot"
echo "  sudo systemctl restart quicsub-webapp  - Restart webapp"
