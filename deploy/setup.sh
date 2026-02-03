#!/bin/bash

# QuicSub Bot - AWS Deployment Setup Script
# Run this script on your AWS EC2 instance

echo "========================================="
echo "   QuicSub Bot - AWS Deployment Setup"
echo "========================================="

# Update system
echo "[1/7] Updating system packages..."
sudo apt update && sudo apt upgrade -y

# Install Python 3.10+ and pip
echo "[2/7] Installing Python and dependencies..."
sudo apt install -y python3 python3-pip python3-venv nginx certbot python3-certbot-nginx

# Create app directory
echo "[3/7] Creating application directory..."
sudo mkdir -p /opt/quicsub
sudo chown $USER:$USER /opt/quicsub

# Create virtual environment
echo "[4/7] Setting up Python virtual environment..."
cd /opt/quicsub
python3 -m venv venv
source venv/bin/activate

# Install Python packages
echo "[5/7] Installing Python packages..."
pip install --upgrade pip
pip install python-telegram-bot==20.7 Flask==3.0.0 aiohttp==3.9.1 gunicorn==21.2.0 requests==2.31.0

# Create data directory
echo "[6/7] Creating data directory..."
mkdir -p /opt/quicsub/data
echo "{}" > /opt/quicsub/data/verified_ips.json

echo "[7/7] Setup complete!"
echo ""
echo "Next steps:"
echo "1. Upload your bot files to /opt/quicsub/"
echo "2. Edit config.py with your settings"
echo "3. Run: sudo bash /opt/quicsub/deploy/install_services.sh"
echo ""
