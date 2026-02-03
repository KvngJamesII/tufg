"""
QuicSub Bot Database Handler
SQLite database for users, referrals, channels, gift codes, and settings
"""

import sqlite3
import json
import os
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Tuple
import random
from config import (
    DATABASE_PATH, MIN_REFERRAL_POINTS, MAX_REFERRAL_POINTS,
    FREQUENT_POINTS, FREQUENT_WEIGHT, DEFAULT_EXCHANGE_RATE
)


class Database:
    def __init__(self):
        # Ensure data directory exists
        os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
        self.conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.create_tables()
        self.init_settings()

    def create_tables(self):
        """Create all necessary database tables"""
        cursor = self.conn.cursor()

        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                balance INTEGER DEFAULT 0,
                referral_code TEXT UNIQUE,
                referred_by INTEGER,
                referral_count INTEGER DEFAULT 0,
                ip_address TEXT,
                is_banned INTEGER DEFAULT 0,
                is_verified INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Referrals table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS referrals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                referrer_id INTEGER,
                referred_id INTEGER,
                points_earned INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (referrer_id) REFERENCES users (user_id),
                FOREIGN KEY (referred_id) REFERENCES users (user_id)
            )
        ''')

        # Required channels table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_name TEXT,
                channel_link TEXT,
                channel_id TEXT UNIQUE,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # User channel joins tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                channel_id TEXT,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id),
                UNIQUE(user_id, channel_id)
            )
        ''')

        # Withdrawals table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS withdrawals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount INTEGER,
                phone_number TEXT,
                network TEXT,
                status TEXT DEFAULT 'pending',
                transaction_id TEXT,
                api_response TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')

        # Gift codes table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS gift_codes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE,
                amount INTEGER,
                max_claims INTEGER,
                current_claims INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP
            )
        ''')

        # Gift code claims table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS gift_code_claims (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code_id INTEGER,
                user_id INTEGER,
                claimed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (code_id) REFERENCES gift_codes (id),
                FOREIGN KEY (user_id) REFERENCES users (user_id),
                UNIQUE(code_id, user_id)
            )
        ''')

        # IP addresses table (for multiple account detection)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ip_addresses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ip_address TEXT,
                user_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')

        # Bot settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        ''')

        # Broadcast messages table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS broadcasts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message TEXT,
                sent_by INTEGER,
                total_users INTEGER,
                successful INTEGER DEFAULT 0,
                failed INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        self.conn.commit()

    def init_settings(self):
        """Initialize default settings"""
        defaults = {
            'exchange_rate': str(DEFAULT_EXCHANGE_RATE),
            'maintenance_mode': '0',
            'withdrawal_enabled': '1',
            'min_withdrawal': '100',
            'max_daily_withdrawals': '3'
        }
        
        cursor = self.conn.cursor()
        for key, value in defaults.items():
            cursor.execute('''
                INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)
            ''', (key, value))
        self.conn.commit()

    # ============ USER OPERATIONS ============

    def create_user(self, user_id: int, username: str, first_name: str, 
                    last_name: str, referred_by: int = None, ip_address: str = None) -> bool:
        """Create a new user"""
        cursor = self.conn.cursor()
        
        # Generate unique referral code
        referral_code = f"QS{user_id}"
        
        try:
            cursor.execute('''
                INSERT INTO users (user_id, username, first_name, last_name, 
                                   referral_code, referred_by, ip_address)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, username, first_name, last_name, referral_code, referred_by, ip_address))
            
            # If referred by someone, record the IP
            if ip_address:
                cursor.execute('''
                    INSERT INTO ip_addresses (ip_address, user_id)
                    VALUES (?, ?)
                ''', (ip_address, user_id))
            
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_user(self, user_id: int) -> Optional[Dict]:
        """Get user by ID"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_user_by_referral_code(self, code: str) -> Optional[Dict]:
        """Get user by referral code"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM users WHERE referral_code = ?', (code,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def update_user_balance(self, user_id: int, amount: int) -> bool:
        """Update user balance (can be positive or negative)"""
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE users SET balance = balance + ? WHERE user_id = ?
        ''', (amount, user_id))
        self.conn.commit()
        return cursor.rowcount > 0

    def set_user_balance(self, user_id: int, balance: int) -> bool:
        """Set user balance to specific amount"""
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE users SET balance = ? WHERE user_id = ?
        ''', (balance, user_id))
        self.conn.commit()
        return cursor.rowcount > 0

    def ban_user(self, user_id: int) -> bool:
        """Ban a user"""
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE users SET is_banned = 1 WHERE user_id = ?
        ''', (user_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def unban_user(self, user_id: int) -> bool:
        """Unban a user"""
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE users SET is_banned = 0 WHERE user_id = ?
        ''', (user_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def is_user_banned(self, user_id: int) -> bool:
        """Check if user is banned"""
        user = self.get_user(user_id)
        return user and user['is_banned'] == 1

    def verify_user(self, user_id: int) -> bool:
        """Mark user as verified"""
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE users SET is_verified = 1 WHERE user_id = ?
        ''', (user_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def get_all_users(self) -> List[Dict]:
        """Get all users"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM users ORDER BY created_at DESC')
        return [dict(row) for row in cursor.fetchall()]

    def get_user_count(self) -> int:
        """Get total user count"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM users')
        return cursor.fetchone()[0]

    def update_last_active(self, user_id: int):
        """Update user's last active timestamp"""
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE users SET last_active = CURRENT_TIMESTAMP WHERE user_id = ?
        ''', (user_id,))
        self.conn.commit()

    # ============ IP VERIFICATION ============

    def check_ip_exists(self, ip_address: str, exclude_user_id: int = None) -> bool:
        """Check if IP address already exists (for multiple account detection)"""
        cursor = self.conn.cursor()
        if exclude_user_id:
            cursor.execute('''
                SELECT COUNT(*) FROM ip_addresses 
                WHERE ip_address = ? AND user_id != ?
            ''', (ip_address, exclude_user_id))
        else:
            cursor.execute('''
                SELECT COUNT(*) FROM ip_addresses WHERE ip_address = ?
            ''', (ip_address,))
        return cursor.fetchone()[0] > 0

    def add_ip_address(self, user_id: int, ip_address: str) -> bool:
        """Add IP address for user"""
        cursor = self.conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO ip_addresses (ip_address, user_id)
                VALUES (?, ?)
            ''', (ip_address, user_id))
            self.conn.commit()
            return True
        except:
            return False

    def update_user_ip(self, user_id: int, ip_address: str):
        """Update user's IP address"""
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE users SET ip_address = ? WHERE user_id = ?
        ''', (ip_address, user_id))
        self.conn.commit()

    # ============ REFERRAL OPERATIONS ============

    def process_referral(self, referrer_id: int, referred_id: int) -> int:
        """Process a referral and return points earned"""
        # Generate random points with weight towards frequent values
        if random.randint(1, 100) <= FREQUENT_WEIGHT:
            points = random.choice(FREQUENT_POINTS)
        else:
            points = random.randint(MIN_REFERRAL_POINTS, MAX_REFERRAL_POINTS)
        
        cursor = self.conn.cursor()
        
        # Record the referral
        cursor.execute('''
            INSERT INTO referrals (referrer_id, referred_id, points_earned)
            VALUES (?, ?, ?)
        ''', (referrer_id, referred_id, points))
        
        # Update referrer's balance and referral count
        cursor.execute('''
            UPDATE users SET balance = balance + ?, referral_count = referral_count + 1
            WHERE user_id = ?
        ''', (points, referrer_id))
        
        self.conn.commit()
        return points

    def get_referral_count(self, user_id: int) -> int:
        """Get user's referral count"""
        user = self.get_user(user_id)
        return user['referral_count'] if user else 0

    def get_referrals(self, user_id: int) -> List[Dict]:
        """Get all referrals for a user"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT r.*, u.username, u.first_name 
            FROM referrals r
            JOIN users u ON r.referred_id = u.user_id
            WHERE r.referrer_id = ?
            ORDER BY r.created_at DESC
        ''', (user_id,))
        return [dict(row) for row in cursor.fetchall()]

    # ============ CHANNEL OPERATIONS ============

    def add_channel(self, channel_name: str, channel_link: str, channel_id: str) -> bool:
        """Add a required channel"""
        cursor = self.conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO channels (channel_name, channel_link, channel_id)
                VALUES (?, ?, ?)
            ''', (channel_name, channel_link, channel_id))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def remove_channel(self, channel_id: str) -> bool:
        """Remove a channel"""
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM channels WHERE channel_id = ?', (channel_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def get_active_channels(self) -> List[Dict]:
        """Get all active required channels"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM channels WHERE is_active = 1')
        return [dict(row) for row in cursor.fetchall()]

    def get_all_channels(self) -> List[Dict]:
        """Get all channels"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM channels')
        return [dict(row) for row in cursor.fetchall()]

    def toggle_channel(self, channel_id: str) -> bool:
        """Toggle channel active status"""
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE channels SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END
            WHERE channel_id = ?
        ''', (channel_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def mark_channel_joined(self, user_id: int, channel_id: str):
        """Mark that user has joined a channel"""
        cursor = self.conn.cursor()
        try:
            cursor.execute('''
                INSERT OR IGNORE INTO user_channels (user_id, channel_id)
                VALUES (?, ?)
            ''', (user_id, channel_id))
            self.conn.commit()
        except:
            pass

    # ============ WITHDRAWAL OPERATIONS ============

    def create_withdrawal(self, user_id: int, amount: int, phone_number: str, 
                          network: str, transaction_id: str = None) -> int:
        """Create a withdrawal record"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO withdrawals (user_id, amount, phone_number, network, transaction_id)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, amount, phone_number, network, transaction_id))
        self.conn.commit()
        return cursor.lastrowid

    def update_withdrawal_status(self, withdrawal_id: int, status: str, 
                                  api_response: str = None) -> bool:
        """Update withdrawal status"""
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE withdrawals SET status = ?, api_response = ?
            WHERE id = ?
        ''', (status, api_response, withdrawal_id))
        self.conn.commit()
        return cursor.rowcount > 0

    def get_user_withdrawals_today(self, user_id: int) -> int:
        """Get count of user's withdrawals in the last 24 hours"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT COUNT(*) FROM withdrawals 
            WHERE user_id = ? AND created_at >= datetime('now', '-24 hours')
            AND status != 'cancelled'
        ''', (user_id,))
        return cursor.fetchone()[0]

    def get_withdrawal(self, withdrawal_id: int) -> Optional[Dict]:
        """Get withdrawal by ID"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM withdrawals WHERE id = ?', (withdrawal_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_all_withdrawals(self, limit: int = 100) -> List[Dict]:
        """Get all withdrawals"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT w.*, u.username, u.first_name 
            FROM withdrawals w
            JOIN users u ON w.user_id = u.user_id
            ORDER BY w.created_at DESC
            LIMIT ?
        ''', (limit,))
        return [dict(row) for row in cursor.fetchall()]

    # ============ GIFT CODE OPERATIONS ============

    def create_gift_code(self, code: str, amount: int, max_claims: int, 
                         expires_at: datetime = None) -> bool:
        """Create a new gift code"""
        cursor = self.conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO gift_codes (code, amount, max_claims, expires_at)
                VALUES (?, ?, ?, ?)
            ''', (code, amount, max_claims, expires_at))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_gift_code(self, code: str) -> Optional[Dict]:
        """Get gift code by code string"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM gift_codes WHERE code = ?', (code,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def claim_gift_code(self, code: str, user_id: int) -> Tuple[bool, str, int]:
        """
        Claim a gift code
        Returns: (success, message, amount)
        """
        gift_code = self.get_gift_code(code)
        
        if not gift_code:
            return False, "invalid", 0
        
        if not gift_code['is_active']:
            return False, "expired", 0
        
        if gift_code['current_claims'] >= gift_code['max_claims']:
            return False, "expired", 0
        
        # Check if user already claimed
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT COUNT(*) FROM gift_code_claims 
            WHERE code_id = ? AND user_id = ?
        ''', (gift_code['id'], user_id))
        
        if cursor.fetchone()[0] > 0:
            return False, "already_claimed", 0
        
        # Process the claim
        cursor.execute('''
            INSERT INTO gift_code_claims (code_id, user_id) VALUES (?, ?)
        ''', (gift_code['id'], user_id))
        
        cursor.execute('''
            UPDATE gift_codes SET current_claims = current_claims + 1 WHERE id = ?
        ''', (gift_code['id'],))
        
        cursor.execute('''
            UPDATE users SET balance = balance + ? WHERE user_id = ?
        ''', (gift_code['amount'], user_id))
        
        self.conn.commit()
        return True, "success", gift_code['amount']

    def get_all_gift_codes(self) -> List[Dict]:
        """Get all gift codes"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM gift_codes ORDER BY created_at DESC')
        return [dict(row) for row in cursor.fetchall()]

    def deactivate_gift_code(self, code: str) -> bool:
        """Deactivate a gift code"""
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE gift_codes SET is_active = 0 WHERE code = ?
        ''', (code,))
        self.conn.commit()
        return cursor.rowcount > 0

    # ============ SETTINGS OPERATIONS ============

    def get_setting(self, key: str) -> Optional[str]:
        """Get a setting value"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
        row = cursor.fetchone()
        return row[0] if row else None

    def set_setting(self, key: str, value: str) -> bool:
        """Set a setting value"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)
        ''', (key, value))
        self.conn.commit()
        return True

    def get_exchange_rate(self) -> float:
        """Get current exchange rate"""
        rate = self.get_setting('exchange_rate')
        return float(rate) if rate else DEFAULT_EXCHANGE_RATE

    def set_exchange_rate(self, rate: float) -> bool:
        """Set exchange rate"""
        return self.set_setting('exchange_rate', str(rate))

    def is_maintenance_mode(self) -> bool:
        """Check if bot is in maintenance mode"""
        return self.get_setting('maintenance_mode') == '1'

    def toggle_maintenance(self) -> bool:
        """Toggle maintenance mode"""
        current = self.get_setting('maintenance_mode')
        new_value = '0' if current == '1' else '1'
        self.set_setting('maintenance_mode', new_value)
        return new_value == '1'

    def is_withdrawal_enabled(self) -> bool:
        """Check if withdrawals are enabled"""
        return self.get_setting('withdrawal_enabled') == '1'

    def toggle_withdrawal(self) -> bool:
        """Toggle withdrawal enabled status"""
        current = self.get_setting('withdrawal_enabled')
        new_value = '0' if current == '1' else '1'
        self.set_setting('withdrawal_enabled', new_value)
        return new_value == '1'

    # ============ BROADCAST OPERATIONS ============

    def create_broadcast(self, message: str, sent_by: int, total_users: int) -> int:
        """Create a broadcast record"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO broadcasts (message, sent_by, total_users)
            VALUES (?, ?, ?)
        ''', (message, sent_by, total_users))
        self.conn.commit()
        return cursor.lastrowid

    def update_broadcast_stats(self, broadcast_id: int, successful: int, failed: int):
        """Update broadcast statistics"""
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE broadcasts SET successful = ?, failed = ? WHERE id = ?
        ''', (successful, failed, broadcast_id))
        self.conn.commit()

    # ============ STATISTICS ============

    def get_statistics(self) -> Dict:
        """Get bot statistics"""
        cursor = self.conn.cursor()
        
        # Total users
        cursor.execute('SELECT COUNT(*) FROM users')
        total_users = cursor.fetchone()[0]
        
        # Total referrals
        cursor.execute('SELECT COUNT(*) FROM referrals')
        total_referrals = cursor.fetchone()[0]
        
        # Total withdrawals
        cursor.execute('SELECT COUNT(*) FROM withdrawals WHERE status = "success"')
        total_withdrawals = cursor.fetchone()[0]
        
        # Total withdrawal amount
        cursor.execute('SELECT COALESCE(SUM(amount), 0) FROM withdrawals WHERE status = "success"')
        total_withdrawn = cursor.fetchone()[0]
        
        # Active users (last 24 hours)
        cursor.execute('''
            SELECT COUNT(*) FROM users 
            WHERE last_active >= datetime('now', '-24 hours')
        ''')
        active_users = cursor.fetchone()[0]
        
        # New users today
        cursor.execute('''
            SELECT COUNT(*) FROM users 
            WHERE created_at >= date('now')
        ''')
        new_users_today = cursor.fetchone()[0]
        
        return {
            'total_users': total_users,
            'total_referrals': total_referrals,
            'total_withdrawals': total_withdrawals,
            'total_withdrawn': total_withdrawn,
            'active_users': active_users,
            'new_users_today': new_users_today
        }

    def close(self):
        """Close database connection"""
        self.conn.close()


# Create global database instance
db = Database()
