# 🚀 QuicSub AWS Deployment Guide

## Prerequisites
- AWS EC2 instance (Ubuntu 22.04 LTS recommended)
- Domain name (optional but recommended for HTTPS)
- SSH access to your instance

---

## Step 1: Connect to Your AWS Instance

```bash
ssh -i your-key.pem ubuntu@YOUR_EC2_PUBLIC_IP
```

---

## Step 2: Upload Files to AWS

### Option A: Using SCP (from your local Windows machine)
Open PowerShell and run:

```powershell
# Upload entire quicsub-bot folder
scp -i "C:\path\to\your-key.pem" -r "C:\Users\HomePC\Downloads\sos\quicsub-bot" ubuntu@YOUR_EC2_IP:/home/ubuntu/
```

### Option B: Using Git
If you push to a Git repository:

```bash
# On AWS instance
cd /home/ubuntu
git clone https://github.com/yourusername/quicsub-bot.git
```

### Option C: Using FileZilla (SFTP)
1. Host: YOUR_EC2_IP
2. Username: ubuntu
3. Key file: your-key.pem
4. Upload quicsub-bot folder to /home/ubuntu/

---

## Step 3: Run Setup Script

```bash
# Make scripts executable
chmod +x /home/ubuntu/quicsub-bot/deploy/*.sh

# Run setup
bash /home/ubuntu/quicsub-bot/deploy/setup.sh
```

---

## Step 4: Move Files to /opt/quicsub

```bash
# Copy files
sudo cp -r /home/ubuntu/quicsub-bot/* /opt/quicsub/
sudo chown -R ubuntu:ubuntu /opt/quicsub
```

---

## Step 5: Configure the Bot

```bash
cd /opt/quicsub
nano config.py
```

Update these settings:

```python
# VTU Naija API - GET YOUR KEY FROM vtunaija.com.ng
VTU_API_KEY = "YOUR_ACTUAL_VTU_API_KEY"

# Web App URL - Use your EC2 public IP or domain
WEBAPP_URL = "http://YOUR_EC2_PUBLIC_IP"  # or https://yourdomain.com
```

Save: `Ctrl+X`, then `Y`, then `Enter`

---

## Step 6: Configure Nginx

```bash
# Copy nginx config
sudo cp /opt/quicsub/deploy/nginx.conf /etc/nginx/sites-available/quicsub

# Edit and replace YOUR_DOMAIN.com with your IP or domain
sudo nano /etc/nginx/sites-available/quicsub

# Enable site
sudo ln -s /etc/nginx/sites-available/quicsub /etc/nginx/sites-enabled/

# Remove default site
sudo rm /etc/nginx/sites-enabled/default

# Test nginx config
sudo nginx -t

# Restart nginx
sudo systemctl restart nginx
```

---

## Step 7: Install & Start Services

```bash
sudo bash /opt/quicsub/deploy/install_services.sh
```

---

## Step 8: Configure AWS Security Group

In AWS Console → EC2 → Security Groups → Your Instance's Security Group:

Add Inbound Rules:
| Type | Port | Source |
|------|------|--------|
| HTTP | 80 | 0.0.0.0/0 |
| HTTPS | 443 | 0.0.0.0/0 |
| Custom TCP | 5000 | 0.0.0.0/0 |

---

## Step 9: (Optional) Setup SSL with Let's Encrypt

If you have a domain pointed to your EC2 IP:

```bash
sudo certbot --nginx -d yourdomain.com
```

Then update `config.py`:
```python
WEBAPP_URL = "https://yourdomain.com"
```

Restart the bot:
```bash
sudo systemctl restart quicsub-bot
```

---

## 🔧 Useful Commands

### Check Status
```bash
sudo systemctl status quicsub-bot
sudo systemctl status quicsub-webapp
```

### View Logs
```bash
# Bot logs
sudo journalctl -u quicsub-bot -f

# Webapp logs
sudo journalctl -u quicsub-webapp -f
```

### Restart Services
```bash
sudo systemctl restart quicsub-bot
sudo systemctl restart quicsub-webapp
```

### Stop Services
```bash
sudo systemctl stop quicsub-bot
sudo systemctl stop quicsub-webapp
```

---

## 🔍 Troubleshooting

### Bot not responding
```bash
# Check if running
sudo systemctl status quicsub-bot

# View errors
sudo journalctl -u quicsub-bot -n 50
```

### Web app not accessible
```bash
# Check if running
sudo systemctl status quicsub-webapp

# Check nginx
sudo nginx -t
sudo systemctl status nginx

# Check firewall
sudo ufw status
```

### Database issues
```bash
# Check database file
ls -la /opt/quicsub/data/

# Reset database (WARNING: deletes all data)
rm /opt/quicsub/data/quicsub.db
sudo systemctl restart quicsub-bot
```

---

## 📱 Test Your Bot

1. Open Telegram
2. Search for your bot username
3. Click Start
4. You should see the verification button
5. Click to verify via your web app

---

## 🔐 Security Tips

1. **Never commit your API keys** to public repositories
2. **Use environment variables** for sensitive data in production
3. **Enable UFW firewall**:
   ```bash
   sudo ufw allow 22
   sudo ufw allow 80
   sudo ufw allow 443
   sudo ufw enable
   ```
4. **Keep your system updated**:
   ```bash
   sudo apt update && sudo apt upgrade -y
   ```

---

## Quick Deploy Commands (Copy-Paste Ready)

```bash
# Full deployment in one go (after uploading files)
cd /home/ubuntu
chmod +x quicsub-bot/deploy/*.sh
bash quicsub-bot/deploy/setup.sh
sudo cp -r quicsub-bot/* /opt/quicsub/
sudo chown -R ubuntu:ubuntu /opt/quicsub
sudo cp /opt/quicsub/deploy/nginx.conf /etc/nginx/sites-available/quicsub
sudo ln -sf /etc/nginx/sites-available/quicsub /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo systemctl restart nginx
sudo bash /opt/quicsub/deploy/install_services.sh
```

Then just edit config.py with your VTU API key and webapp URL!
