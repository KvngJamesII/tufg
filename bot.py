"""
QuicSub Telegram Bot
Main bot file with all handlers and features
"""

import asyncio
import logging
import json
import random
import string
import aiohttp
from datetime import datetime
from typing import Optional

from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
    WebAppInfo
)
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)
from telegram.constants import ParseMode, ChatMemberStatus

from config import (
    BOT_TOKEN, ADMIN_USER_ID, EMOJIS, MESSAGES, WEBAPP_URL,
    WITHDRAWAL_AMOUNTS, MAX_WITHDRAWALS_PER_DAY, NETWORK_IDS
)
from database import db
from vtu_api import vtu_api

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Conversation states
(PHONE_INPUT, NETWORK_SELECT, AMOUNT_SELECT, 
 ADMIN_BROADCAST, ADMIN_ADD_BALANCE, ADMIN_REMOVE_BALANCE,
 ADMIN_BAN_USER, ADMIN_UNBAN_USER, ADMIN_GIFT_CODE_AMOUNT,
 ADMIN_GIFT_CODE_CLAIMS, ADMIN_CHANNEL_NAME, ADMIN_CHANNEL_LINK,
 ADMIN_EXCHANGE_RATE, GIFT_CODE_INPUT) = range(14)


# ============ HELPER FUNCTIONS ============

def get_main_menu_keyboard():
    """Get the main menu reply keyboard"""
    keyboard = [
        [KeyboardButton(f"{EMOJIS['link']} Refer"), KeyboardButton(f"{EMOJIS['money']} Withdraw")],
        [KeyboardButton(f"{EMOJIS['coin']} Balance"), KeyboardButton(f"{EMOJIS['gift']} Gift Code")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def get_admin_keyboard():
    """Get admin panel keyboard"""
    keyboard = [
        [InlineKeyboardButton(f"{EMOJIS['chart']} Statistics", callback_data="admin_stats")],
        [InlineKeyboardButton(f"{EMOJIS['users']} Users", callback_data="admin_users"),
         InlineKeyboardButton(f"{EMOJIS['ban']} Ban User", callback_data="admin_ban")],
        [InlineKeyboardButton(f"{EMOJIS['unlock']} Unban User", callback_data="admin_unban"),
         InlineKeyboardButton(f"{EMOJIS['coin']} Add Balance", callback_data="admin_add_bal")],
        [InlineKeyboardButton(f"{EMOJIS['money']} Remove Balance", callback_data="admin_remove_bal"),
         InlineKeyboardButton(f"{EMOJIS['gift']} Create Gift Code", callback_data="admin_gift")],
        [InlineKeyboardButton(f"{EMOJIS['bell']} Channels", callback_data="admin_channels"),
         InlineKeyboardButton(f"{EMOJIS['megaphone']} Broadcast", callback_data="admin_broadcast")],
        [InlineKeyboardButton(f"{EMOJIS['settings']} Toggle Maintenance", callback_data="admin_maintenance"),
         InlineKeyboardButton(f"{EMOJIS['money']} Toggle Withdrawals", callback_data="admin_toggle_withdraw")],
        [InlineKeyboardButton(f"{EMOJIS['chart']} Set Exchange Rate", callback_data="admin_exchange")],
        [InlineKeyboardButton(f"{EMOJIS['refresh']} Refresh", callback_data="admin_panel")]
    ]
    return InlineKeyboardMarkup(keyboard)


async def check_user_verification(user_id: int) -> dict:
    """Check if user is verified via web app"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{WEBAPP_URL}/api/check/{user_id}") as response:
                if response.status == 200:
                    return await response.json()
    except Exception as e:
        logger.error(f"Error checking verification: {e}")
    return {'verified': False}


async def check_channels_joined(context: ContextTypes.DEFAULT_TYPE, user_id: int) -> tuple:
    """
    Check if user has joined all required channels
    Returns (all_joined: bool, not_joined_channels: list)
    """
    channels = db.get_active_channels()
    not_joined = []
    
    for channel in channels:
        try:
            member = await context.bot.get_chat_member(
                chat_id=channel['channel_id'],
                user_id=user_id
            )
            if member.status not in [ChatMemberStatus.MEMBER, ChatMemberStatus.ADMINISTRATOR, 
                                      ChatMemberStatus.OWNER]:
                not_joined.append(channel)
        except Exception as e:
            logger.error(f"Error checking channel {channel['channel_id']}: {e}")
            # If we can't check, assume not joined
            not_joined.append(channel)
    
    return len(not_joined) == 0, not_joined


def get_channel_keyboard(channels: list, include_verify: bool = True):
    """Generate inline keyboard for channel joining"""
    keyboard = []
    for channel in channels:
        keyboard.append([
            InlineKeyboardButton(
                f"{EMOJIS['bell']} {channel['channel_name']}",
                url=channel['channel_link']
            )
        ])
    
    if include_verify:
        keyboard.append([
            InlineKeyboardButton(f"{EMOJIS['check']} Verify", callback_data="verify_channels")
        ])
    
    return InlineKeyboardMarkup(keyboard)


def get_network_keyboard():
    """Get network selection keyboard"""
    keyboard = [
        [KeyboardButton(f"{EMOJIS['mtn']} MTN"), KeyboardButton(f"{EMOJIS['airtel']} Airtel")],
        [KeyboardButton(f"{EMOJIS['glo']} GLO"), KeyboardButton(f"{EMOJIS['9mobile']} 9Mobile")],
        [KeyboardButton(f"{EMOJIS['back']} Cancel")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def get_amount_keyboard(balance: int):
    """Get withdrawal amount selection keyboard"""
    keyboard = []
    for amount in WITHDRAWAL_AMOUNTS:
        emoji = EMOJIS['check'] if balance >= amount else EMOJIS['cross']
        keyboard.append([KeyboardButton(f"{emoji} ₦{amount}")])
    keyboard.append([KeyboardButton(f"{EMOJIS['back']} Cancel")])
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


# ============ COMMAND HANDLERS ============

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    user_id = user.id
    
    # Check if user is admin
    if user_id == ADMIN_USER_ID:
        return await admin_panel(update, context)
    
    # Check maintenance mode
    if db.is_maintenance_mode():
        await update.message.reply_text(
            MESSAGES['maintenance'],
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    # Check if user is banned
    if db.is_user_banned(user_id):
        await update.message.reply_text(
            MESSAGES['banned'],
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    # Check for referral code in start parameter
    referral_code = None
    if context.args and len(context.args) > 0:
        referral_code = context.args[0]
    
    # Check if user exists
    existing_user = db.get_user(user_id)
    
    if not existing_user:
        # New user - need verification
        # Check IP verification status
        verification = await check_user_verification(user_id)
        
        if not verification.get('verified'):
            # Send verification link
            verification_url = f"{WEBAPP_URL}/start/{user_id}"
            if referral_code:
                verification_url += f"?ref={referral_code}"
            
            keyboard = [[
                InlineKeyboardButton(
                    f"{EMOJIS['lock']} Verify Account",
                    url=verification_url
                )
            ]]
            
            await update.message.reply_text(
                MESSAGES['ip_verify'],
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode=ParseMode.MARKDOWN
            )
            return
        
        # Check for multiple accounts from same IP
        ip_address = verification.get('ip')
        if ip_address and db.check_ip_exists(ip_address):
            await update.message.reply_text(
                MESSAGES['multiple_account'],
                parse_mode=ParseMode.MARKDOWN
            )
            return
        
        # Get referrer if valid
        referred_by = None
        if referral_code:
            referrer = db.get_user_by_referral_code(referral_code)
            if referrer and referrer['user_id'] != user_id:
                referred_by = referrer['user_id']
        
        # Create new user
        db.create_user(
            user_id=user_id,
            username=user.username or "",
            first_name=user.first_name or "",
            last_name=user.last_name or "",
            referred_by=referred_by,
            ip_address=ip_address
        )
        db.verify_user(user_id)
        
        # Store referrer info for later processing (after channel join)
        if referred_by:
            context.user_data['pending_referrer'] = referred_by
    else:
        db.update_last_active(user_id)
    
    # Check if there are required channels
    channels = db.get_active_channels()
    
    if channels:
        all_joined, not_joined = await check_channels_joined(context, user_id)
        
        if not all_joined:
            # User needs to join channels
            username = user.first_name or user.username or "User"
            welcome_text = MESSAGES['welcome'].format(username=username)
            
            await update.message.reply_text(
                welcome_text,
                parse_mode=ParseMode.MARKDOWN
            )
            
            await update.message.reply_text(
                MESSAGES['join_channels'].format(channels=""),
                reply_markup=get_channel_keyboard(not_joined),
                parse_mode=ParseMode.MARKDOWN
            )
            return
    
    # Process pending referral if exists
    if 'pending_referrer' in context.user_data:
        referrer_id = context.user_data.pop('pending_referrer')
        points = db.process_referral(referrer_id, user_id)
        
        # Notify referrer
        try:
            referrer = db.get_user(referrer_id)
            await context.bot.send_message(
                chat_id=referrer_id,
                text=MESSAGES['referral_earned'].format(
                    username=user.first_name or user.username or "Someone",
                    points=points
                ),
                parse_mode=ParseMode.MARKDOWN
            )
        except Exception as e:
            logger.error(f"Error notifying referrer: {e}")
    
    # Show welcome and main menu
    username = user.first_name or user.username or "User"
    welcome_text = MESSAGES['welcome'].format(username=username)
    
    await update.message.reply_text(
        welcome_text,
        reply_markup=get_main_menu_keyboard(),
        parse_mode=ParseMode.MARKDOWN
    )


async def verify_channels_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle channel verification callback"""
    query = update.callback_query
    await query.answer()
    
    user = update.effective_user
    user_id = user.id
    
    all_joined, not_joined = await check_channels_joined(context, user_id)
    
    if all_joined:
        # Process pending referral
        if 'pending_referrer' in context.user_data:
            referrer_id = context.user_data.pop('pending_referrer')
            points = db.process_referral(referrer_id, user_id)
            
            # Notify referrer
            try:
                await context.bot.send_message(
                    chat_id=referrer_id,
                    text=MESSAGES['referral_earned'].format(
                        username=user.first_name or user.username or "Someone",
                        points=points
                    ),
                    parse_mode=ParseMode.MARKDOWN
                )
            except Exception as e:
                logger.error(f"Error notifying referrer: {e}")
        
        await query.message.edit_text(
            MESSAGES['verification_success'],
            parse_mode=ParseMode.MARKDOWN
        )
        
        # Send main menu
        username = user.first_name or user.username or "User"
        await context.bot.send_message(
            chat_id=user_id,
            text=f"{EMOJIS['party']} You're all set! Use the menu below:",
            reply_markup=get_main_menu_keyboard()
        )
    else:
        await query.message.edit_text(
            MESSAGES['verification_failed'] + "\n\n" + 
            MESSAGES['join_channels'].format(channels=""),
            reply_markup=get_channel_keyboard(not_joined),
            parse_mode=ParseMode.MARKDOWN
        )


# ============ MENU HANDLERS ============

async def handle_menu_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle reply keyboard menu button presses"""
    text = update.message.text
    user_id = update.effective_user.id
    
    # Check maintenance mode
    if db.is_maintenance_mode() and user_id != ADMIN_USER_ID:
        await update.message.reply_text(
            MESSAGES['maintenance'],
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END
    
    # Check if banned
    if db.is_user_banned(user_id):
        await update.message.reply_text(
            MESSAGES['banned'],
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END
    
    if "Refer" in text:
        return await refer_handler(update, context)
    elif "Withdraw" in text:
        return await withdraw_start(update, context)
    elif "Balance" in text:
        return await balance_handler(update, context)
    elif "Gift Code" in text:
        return await gift_code_start(update, context)


async def refer_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle referral menu"""
    user = db.get_user(update.effective_user.id)
    
    if not user:
        await update.message.reply_text(
            f"{EMOJIS['warning']} Please start the bot first with /start"
        )
        return
    
    bot_username = (await context.bot.get_me()).username
    referral_link = f"https://t.me/{bot_username}?start={user['referral_code']}"
    referral_count = user['referral_count']
    
    message = MESSAGES['referral_info'].format(
        referral_link=referral_link,
        referral_count=referral_count
    )
    
    keyboard = [[
        InlineKeyboardButton(
            f"{EMOJIS['send']} Share Link",
            url=f"https://t.me/share/url?url={referral_link}&text=Join QuicSub and earn free airtime! 🎁"
        )
    ]]
    
    await update.message.reply_text(
        message,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.MARKDOWN
    )


async def balance_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle balance check"""
    user = db.get_user(update.effective_user.id)
    
    if not user:
        await update.message.reply_text(
            f"{EMOJIS['warning']} Please start the bot first with /start"
        )
        return
    
    balance = user['balance']
    exchange_rate = db.get_exchange_rate()
    naira_value = int(balance * exchange_rate)
    
    message = MESSAGES['balance_info'].format(
        balance=balance,
        rate=100,
        naira=int(100 * exchange_rate),
        naira_value=naira_value
    )
    
    await update.message.reply_text(
        message,
        parse_mode=ParseMode.MARKDOWN
    )


# ============ WITHDRAWAL HANDLERS ============

async def withdraw_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start withdrawal process"""
    user = db.get_user(update.effective_user.id)
    
    if not user:
        await update.message.reply_text(
            f"{EMOJIS['warning']} Please start the bot first with /start"
        )
        return ConversationHandler.END
    
    # Check if withdrawals are enabled
    if not db.is_withdrawal_enabled():
        await update.message.reply_text(
            f"{EMOJIS['warning']} *Withdrawals Paused*\n\nWithdrawals are temporarily paused. Please try again later.",
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END
    
    # Check daily withdrawal limit
    withdrawals_today = db.get_user_withdrawals_today(user['user_id'])
    if withdrawals_today >= MAX_WITHDRAWALS_PER_DAY:
        await update.message.reply_text(
            MESSAGES['withdrawal_limit'],
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END
    
    # Check minimum balance
    if user['balance'] < min(WITHDRAWAL_AMOUNTS):
        await update.message.reply_text(
            f"{EMOJIS['sad']} *Insufficient Balance*\n\n"
            f"Your balance: *{user['balance']}c*\n"
            f"Minimum withdrawal: *{min(WITHDRAWAL_AMOUNTS)}c*\n\n"
            f"{EMOJIS['gift']} Refer friends to earn more!",
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END
    
    await update.message.reply_text(
        MESSAGES['withdraw_phone'],
        reply_markup=ReplyKeyboardMarkup([[KeyboardButton(f"{EMOJIS['back']} Cancel")]], resize_keyboard=True),
        parse_mode=ParseMode.MARKDOWN
    )
    
    return PHONE_INPUT


async def phone_input_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle phone number input"""
    text = update.message.text
    
    if "Cancel" in text:
        await update.message.reply_text(
            f"{EMOJIS['cross']} Withdrawal cancelled.",
            reply_markup=get_main_menu_keyboard()
        )
        return ConversationHandler.END
    
    # Validate phone number
    is_valid, message = vtu_api.validate_phone_number(text)
    
    if not is_valid:
        await update.message.reply_text(
            f"{EMOJIS['warning']} {message}\n\nPlease enter a valid 11-digit Nigerian phone number:",
            parse_mode=ParseMode.MARKDOWN
        )
        return PHONE_INPUT
    
    # Store phone number
    context.user_data['withdraw_phone'] = text.strip()
    
    # Auto-detect network suggestion
    detected_network = vtu_api.detect_network(text)
    network_hint = f"\n\n{EMOJIS['lightning']} Detected: *{detected_network}*" if detected_network else ""
    
    await update.message.reply_text(
        MESSAGES['withdraw_network'] + network_hint,
        reply_markup=get_network_keyboard(),
        parse_mode=ParseMode.MARKDOWN
    )
    
    return NETWORK_SELECT


async def network_select_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle network selection"""
    text = update.message.text
    
    if "Cancel" in text:
        await update.message.reply_text(
            f"{EMOJIS['cross']} Withdrawal cancelled.",
            reply_markup=get_main_menu_keyboard()
        )
        return ConversationHandler.END
    
    # Parse network from button text
    network = None
    if "MTN" in text:
        network = "MTN"
    elif "Airtel" in text:
        network = "AIRTEL"
    elif "GLO" in text:
        network = "GLO"
    elif "9Mobile" in text:
        network = "9MOBILE"
    
    if not network:
        await update.message.reply_text(
            f"{EMOJIS['warning']} Please select a valid network:",
            reply_markup=get_network_keyboard()
        )
        return NETWORK_SELECT
    
    context.user_data['withdraw_network'] = network
    
    # Get user balance
    user = db.get_user(update.effective_user.id)
    
    await update.message.reply_text(
        MESSAGES['withdraw_amount'].format(balance=user['balance']),
        reply_markup=get_amount_keyboard(user['balance']),
        parse_mode=ParseMode.MARKDOWN
    )
    
    return AMOUNT_SELECT


async def amount_select_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle amount selection and process withdrawal"""
    text = update.message.text
    user_id = update.effective_user.id
    
    if "Cancel" in text:
        await update.message.reply_text(
            f"{EMOJIS['cross']} Withdrawal cancelled.",
            reply_markup=get_main_menu_keyboard()
        )
        return ConversationHandler.END
    
    # Parse amount
    amount = None
    for amt in WITHDRAWAL_AMOUNTS:
        if f"₦{amt}" in text:
            amount = amt
            break
    
    if not amount:
        await update.message.reply_text(
            f"{EMOJIS['warning']} Please select a valid amount:",
            reply_markup=get_amount_keyboard(db.get_user(user_id)['balance'])
        )
        return AMOUNT_SELECT
    
    # Check balance
    user = db.get_user(user_id)
    exchange_rate = db.get_exchange_rate()
    required_coins = int(amount / exchange_rate)
    
    if user['balance'] < required_coins:
        await update.message.reply_text(
            MESSAGES['insufficient_funds'].format(
                balance=user['balance'],
                required=required_coins
            ),
            reply_markup=get_main_menu_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END
    
    phone = context.user_data.get('withdraw_phone')
    network = context.user_data.get('withdraw_network')
    
    # Send processing message
    processing_msg = await update.message.reply_text(
        MESSAGES['withdraw_processing'].format(
            phone=phone,
            network=network,
            amount=amount
        ),
        reply_markup=ReplyKeyboardRemove(),
        parse_mode=ParseMode.MARKDOWN
    )
    
    # Create withdrawal record
    withdrawal_id = db.create_withdrawal(
        user_id=user_id,
        amount=amount,
        phone_number=phone,
        network=network
    )
    
    # Deduct balance
    db.update_user_balance(user_id, -required_coins)
    
    # Process airtime via VTU API
    success, message, response = await vtu_api.send_airtime(phone, network, amount)
    
    if success:
        # Update withdrawal status
        db.update_withdrawal_status(withdrawal_id, 'success', json.dumps(response))
        
        # Edit processing message to success
        await processing_msg.edit_text(
            MESSAGES['withdraw_success'].format(
                phone=phone,
                network=network,
                amount=amount
            ),
            parse_mode=ParseMode.MARKDOWN
        )
    else:
        # Refund balance
        db.update_user_balance(user_id, required_coins)
        db.update_withdrawal_status(withdrawal_id, 'failed', message)
        
        # Edit processing message to failed
        await processing_msg.edit_text(
            MESSAGES['withdraw_failed'].format(reason=message),
            parse_mode=ParseMode.MARKDOWN
        )
    
    # Show main menu
    await context.bot.send_message(
        chat_id=user_id,
        text=f"{EMOJIS['home']} Main Menu",
        reply_markup=get_main_menu_keyboard()
    )
    
    # Clear user data
    context.user_data.pop('withdraw_phone', None)
    context.user_data.pop('withdraw_network', None)
    
    return ConversationHandler.END


# ============ GIFT CODE HANDLERS ============

async def gift_code_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start gift code redemption"""
    await update.message.reply_text(
        f"{EMOJIS['gift']} *Enter Gift Code*\n\n"
        f"Enter the gift code you want to redeem:\n\n"
        f"Example: `QUICSUB100`",
        reply_markup=ReplyKeyboardMarkup([[KeyboardButton(f"{EMOJIS['back']} Cancel")]], resize_keyboard=True),
        parse_mode=ParseMode.MARKDOWN
    )
    return GIFT_CODE_INPUT


async def gift_code_input_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle gift code input"""
    text = update.message.text.strip().upper()
    user_id = update.effective_user.id
    
    if "Cancel" in text:
        await update.message.reply_text(
            f"{EMOJIS['cross']} Cancelled.",
            reply_markup=get_main_menu_keyboard()
        )
        return ConversationHandler.END
    
    # Try to claim the gift code
    success, result, amount = db.claim_gift_code(text, user_id)
    
    if success:
        user = db.get_user(user_id)
        await update.message.reply_text(
            MESSAGES['gift_code_success'].format(
                amount=amount,
                new_balance=user['balance']
            ),
            reply_markup=get_main_menu_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    elif result == "invalid":
        await update.message.reply_text(
            MESSAGES['gift_code_invalid'],
            reply_markup=get_main_menu_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    elif result == "already_claimed":
        await update.message.reply_text(
            MESSAGES['gift_code_used'],
            reply_markup=get_main_menu_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    elif result == "expired":
        await update.message.reply_text(
            MESSAGES['gift_code_expired'],
            reply_markup=get_main_menu_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    
    return ConversationHandler.END


# ============ ADMIN HANDLERS ============

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show admin panel"""
    user_id = update.effective_user.id
    
    if user_id != ADMIN_USER_ID:
        return
    
    stats = db.get_statistics()
    maintenance = "🔴 ON" if db.is_maintenance_mode() else "🟢 OFF"
    withdrawals = "🟢 ON" if db.is_withdrawal_enabled() else "🔴 OFF"
    exchange_rate = db.get_exchange_rate()
    
    text = (
        f"{EMOJIS['admin']} *Admin Panel*\n"
        f"━━━━━━━━━━━━━━━\n\n"
        f"{EMOJIS['users']} Total Users: *{stats['total_users']}*\n"
        f"{EMOJIS['user']} Active (24h): *{stats['active_users']}*\n"
        f"{EMOJIS['star']} New Today: *{stats['new_users_today']}*\n"
        f"{EMOJIS['link']} Total Referrals: *{stats['total_referrals']}*\n"
        f"{EMOJIS['money']} Total Withdrawn: *₦{stats['total_withdrawn']:,}*\n\n"
        f"{EMOJIS['settings']} Maintenance: {maintenance}\n"
        f"{EMOJIS['money']} Withdrawals: {withdrawals}\n"
        f"{EMOJIS['chart']} Exchange Rate: *{exchange_rate}*\n"
        f"━━━━━━━━━━━━━━━"
    )
    
    if update.callback_query:
        await update.callback_query.message.edit_text(
            text,
            reply_markup=get_admin_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )
    else:
        await update.message.reply_text(
            text,
            reply_markup=get_admin_keyboard(),
            parse_mode=ParseMode.MARKDOWN
        )


async def admin_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle admin panel callbacks"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    if user_id != ADMIN_USER_ID:
        return
    
    data = query.data
    
    if data == "admin_panel":
        return await admin_panel(update, context)
    
    elif data == "admin_stats":
        return await admin_panel(update, context)
    
    elif data == "admin_users":
        users = db.get_all_users()[:20]  # Last 20 users
        text = f"{EMOJIS['users']} *Recent Users*\n\n"
        for u in users:
            status = "🚫" if u['is_banned'] else "✅"
            text += f"{status} `{u['user_id']}` - @{u['username'] or 'N/A'} - {u['balance']}c\n"
        
        keyboard = [[InlineKeyboardButton(f"{EMOJIS['back']} Back", callback_data="admin_panel")]]
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode=ParseMode.MARKDOWN)
    
    elif data == "admin_ban":
        await query.message.edit_text(
            f"{EMOJIS['ban']} *Ban User*\n\nEnter the user ID to ban:",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"{EMOJIS['back']} Cancel", callback_data="admin_panel")]]),
            parse_mode=ParseMode.MARKDOWN
        )
        return ADMIN_BAN_USER
    
    elif data == "admin_unban":
        await query.message.edit_text(
            f"{EMOJIS['unlock']} *Unban User*\n\nEnter the user ID to unban:",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"{EMOJIS['back']} Cancel", callback_data="admin_panel")]]),
            parse_mode=ParseMode.MARKDOWN
        )
        return ADMIN_UNBAN_USER
    
    elif data == "admin_add_bal":
        await query.message.edit_text(
            f"{EMOJIS['coin']} *Add Balance*\n\nEnter in format: `user_id amount`\n\nExample: `123456789 500`",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"{EMOJIS['back']} Cancel", callback_data="admin_panel")]]),
            parse_mode=ParseMode.MARKDOWN
        )
        return ADMIN_ADD_BALANCE
    
    elif data == "admin_remove_bal":
        await query.message.edit_text(
            f"{EMOJIS['money']} *Remove Balance*\n\nEnter in format: `user_id amount`\n\nExample: `123456789 500`",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"{EMOJIS['back']} Cancel", callback_data="admin_panel")]]),
            parse_mode=ParseMode.MARKDOWN
        )
        return ADMIN_REMOVE_BALANCE
    
    elif data == "admin_broadcast":
        await query.message.edit_text(
            f"{EMOJIS['megaphone']} *Broadcast Message*\n\nEnter the message to send to all users:\n\n_Supports Markdown formatting_",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"{EMOJIS['back']} Cancel", callback_data="admin_panel")]]),
            parse_mode=ParseMode.MARKDOWN
        )
        return ADMIN_BROADCAST
    
    elif data == "admin_gift":
        await query.message.edit_text(
            f"{EMOJIS['gift']} *Create Gift Code*\n\nEnter the code name (e.g., QUICSUB100):",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"{EMOJIS['back']} Cancel", callback_data="admin_panel")]]),
            parse_mode=ParseMode.MARKDOWN
        )
        context.user_data['gift_code_step'] = 'name'
        return ADMIN_GIFT_CODE_AMOUNT
    
    elif data == "admin_channels":
        return await admin_channels(update, context)
    
    elif data == "admin_maintenance":
        is_maintenance = db.toggle_maintenance()
        status = "enabled" if is_maintenance else "disabled"
        await query.answer(f"Maintenance mode {status}!")
        return await admin_panel(update, context)
    
    elif data == "admin_toggle_withdraw":
        is_enabled = db.toggle_withdrawal()
        status = "enabled" if is_enabled else "disabled"
        await query.answer(f"Withdrawals {status}!")
        return await admin_panel(update, context)
    
    elif data == "admin_exchange":
        current_rate = db.get_exchange_rate()
        await query.message.edit_text(
            f"{EMOJIS['chart']} *Set Exchange Rate*\n\n"
            f"Current rate: *{current_rate}*\n"
            f"(100c = ₦{int(100 * current_rate)})\n\n"
            f"Enter the new exchange rate:",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"{EMOJIS['back']} Cancel", callback_data="admin_panel")]]),
            parse_mode=ParseMode.MARKDOWN
        )
        return ADMIN_EXCHANGE_RATE
    
    elif data.startswith("admin_channel_"):
        action = data.replace("admin_channel_", "")
        if action == "add":
            await query.message.edit_text(
                f"{EMOJIS['bell']} *Add Channel*\n\nEnter the channel name:",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"{EMOJIS['back']} Cancel", callback_data="admin_channels")]]),
                parse_mode=ParseMode.MARKDOWN
            )
            return ADMIN_CHANNEL_NAME
    
    elif data.startswith("admin_remove_channel_"):
        channel_id = data.replace("admin_remove_channel_", "")
        db.remove_channel(channel_id)
        await query.answer("Channel removed!")
        return await admin_channels(update, context)


async def admin_channels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show channel management"""
    query = update.callback_query
    
    channels = db.get_all_channels()
    
    text = f"{EMOJIS['bell']} *Required Channels*\n\n"
    
    if not channels:
        text += "_No channels added yet_\n"
    
    keyboard = []
    for ch in channels:
        status = "🟢" if ch['is_active'] else "🔴"
        keyboard.append([
            InlineKeyboardButton(f"{status} {ch['channel_name']}", url=ch['channel_link']),
            InlineKeyboardButton("🗑", callback_data=f"admin_remove_channel_{ch['channel_id']}")
        ])
    
    keyboard.append([InlineKeyboardButton(f"{EMOJIS['check']} Add Channel", callback_data="admin_channel_add")])
    keyboard.append([InlineKeyboardButton(f"{EMOJIS['back']} Back", callback_data="admin_panel")])
    
    await query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.MARKDOWN
    )


# Admin input handlers
async def admin_ban_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle ban user input"""
    try:
        user_id = int(update.message.text.strip())
        if db.ban_user(user_id):
            await update.message.reply_text(
                f"{EMOJIS['check']} User `{user_id}` has been banned!",
                parse_mode=ParseMode.MARKDOWN
            )
        else:
            await update.message.reply_text(f"{EMOJIS['cross']} User not found!")
    except ValueError:
        await update.message.reply_text(f"{EMOJIS['warning']} Invalid user ID!")
    
    return ConversationHandler.END


async def admin_unban_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle unban user input"""
    try:
        user_id = int(update.message.text.strip())
        if db.unban_user(user_id):
            await update.message.reply_text(
                f"{EMOJIS['check']} User `{user_id}` has been unbanned!",
                parse_mode=ParseMode.MARKDOWN
            )
        else:
            await update.message.reply_text(f"{EMOJIS['cross']} User not found!")
    except ValueError:
        await update.message.reply_text(f"{EMOJIS['warning']} Invalid user ID!")
    
    return ConversationHandler.END


async def admin_add_balance_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle add balance input"""
    try:
        parts = update.message.text.strip().split()
        user_id = int(parts[0])
        amount = int(parts[1])
        
        if db.update_user_balance(user_id, amount):
            user = db.get_user(user_id)
            await update.message.reply_text(
                f"{EMOJIS['check']} Added *{amount}c* to user `{user_id}`\n"
                f"New balance: *{user['balance']}c*",
                parse_mode=ParseMode.MARKDOWN
            )
        else:
            await update.message.reply_text(f"{EMOJIS['cross']} User not found!")
    except (ValueError, IndexError):
        await update.message.reply_text(f"{EMOJIS['warning']} Invalid format! Use: user_id amount")
    
    return ConversationHandler.END


async def admin_remove_balance_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle remove balance input"""
    try:
        parts = update.message.text.strip().split()
        user_id = int(parts[0])
        amount = int(parts[1])
        
        if db.update_user_balance(user_id, -amount):
            user = db.get_user(user_id)
            await update.message.reply_text(
                f"{EMOJIS['check']} Removed *{amount}c* from user `{user_id}`\n"
                f"New balance: *{user['balance']}c*",
                parse_mode=ParseMode.MARKDOWN
            )
        else:
            await update.message.reply_text(f"{EMOJIS['cross']} User not found!")
    except (ValueError, IndexError):
        await update.message.reply_text(f"{EMOJIS['warning']} Invalid format! Use: user_id amount")
    
    return ConversationHandler.END


async def admin_broadcast_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle broadcast message input"""
    message = update.message.text
    users = db.get_all_users()
    
    broadcast_id = db.create_broadcast(message, update.effective_user.id, len(users))
    
    status_msg = await update.message.reply_text(
        f"{EMOJIS['megaphone']} *Broadcasting...*\n\n"
        f"Progress: 0/{len(users)}",
        parse_mode=ParseMode.MARKDOWN
    )
    
    successful = 0
    failed = 0
    
    for i, user in enumerate(users):
        try:
            await context.bot.send_message(
                chat_id=user['user_id'],
                text=f"{EMOJIS['megaphone']} *Announcement*\n\n{message}",
                parse_mode=ParseMode.MARKDOWN
            )
            successful += 1
        except Exception:
            failed += 1
        
        # Update progress every 10 users
        if (i + 1) % 10 == 0:
            await status_msg.edit_text(
                f"{EMOJIS['megaphone']} *Broadcasting...*\n\n"
                f"Progress: {i + 1}/{len(users)}\n"
                f"{EMOJIS['check']} Success: {successful}\n"
                f"{EMOJIS['cross']} Failed: {failed}",
                parse_mode=ParseMode.MARKDOWN
            )
        
        await asyncio.sleep(0.05)  # Rate limiting
    
    db.update_broadcast_stats(broadcast_id, successful, failed)
    
    await status_msg.edit_text(
        f"{EMOJIS['check']} *Broadcast Complete!*\n\n"
        f"Total: {len(users)}\n"
        f"{EMOJIS['check']} Success: {successful}\n"
        f"{EMOJIS['cross']} Failed: {failed}",
        parse_mode=ParseMode.MARKDOWN
    )
    
    return ConversationHandler.END


async def admin_gift_code_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle gift code creation"""
    step = context.user_data.get('gift_code_step', 'name')
    text = update.message.text.strip()
    
    if step == 'name':
        context.user_data['gift_code_name'] = text.upper()
        context.user_data['gift_code_step'] = 'amount'
        await update.message.reply_text(
            f"{EMOJIS['coin']} Enter the amount (coins) for the gift code:"
        )
        return ADMIN_GIFT_CODE_AMOUNT
    
    elif step == 'amount':
        try:
            amount = int(text)
            context.user_data['gift_code_amount'] = amount
            context.user_data['gift_code_step'] = 'claims'
            await update.message.reply_text(
                f"{EMOJIS['users']} Enter the maximum number of claims:"
            )
            return ADMIN_GIFT_CODE_CLAIMS
        except ValueError:
            await update.message.reply_text(f"{EMOJIS['warning']} Invalid amount! Enter a number:")
            return ADMIN_GIFT_CODE_AMOUNT


async def admin_gift_code_claims_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle gift code claims input"""
    try:
        max_claims = int(update.message.text.strip())
        code = context.user_data.get('gift_code_name')
        amount = context.user_data.get('gift_code_amount')
        
        if db.create_gift_code(code, amount, max_claims):
            await update.message.reply_text(
                f"{EMOJIS['check']} *Gift Code Created!*\n\n"
                f"Code: `{code}`\n"
                f"Amount: *{amount}c*\n"
                f"Max Claims: *{max_claims}*",
                parse_mode=ParseMode.MARKDOWN
            )
        else:
            await update.message.reply_text(f"{EMOJIS['cross']} Code already exists!")
        
        # Clean up
        context.user_data.pop('gift_code_step', None)
        context.user_data.pop('gift_code_name', None)
        context.user_data.pop('gift_code_amount', None)
        
    except ValueError:
        await update.message.reply_text(f"{EMOJIS['warning']} Invalid number! Enter the max claims:")
        return ADMIN_GIFT_CODE_CLAIMS
    
    return ConversationHandler.END


async def admin_channel_name_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle channel name input"""
    context.user_data['channel_name'] = update.message.text.strip()
    await update.message.reply_text(
        f"{EMOJIS['link']} Enter the channel link (e.g., https://t.me/channelname):"
    )
    return ADMIN_CHANNEL_LINK


async def admin_channel_link_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle channel link input and verify bot is admin"""
    link = update.message.text.strip()
    name = context.user_data.get('channel_name')
    
    # Extract channel username from link
    if "t.me/" in link:
        channel_username = "@" + link.split("t.me/")[-1].split("/")[0].split("?")[0]
    elif link.startswith("@"):
        channel_username = link
    else:
        channel_username = "@" + link
    
    try:
        # Try to get channel info
        chat = await context.bot.get_chat(channel_username)
        
        # Check if bot is admin
        bot_member = await context.bot.get_chat_member(chat.id, context.bot.id)
        
        if bot_member.status not in [ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER]:
            await update.message.reply_text(
                f"{EMOJIS['warning']} *Bot is not an admin!*\n\n"
                f"Please add the bot as an admin to the channel first.",
                parse_mode=ParseMode.MARKDOWN
            )
            return ConversationHandler.END
        
        # Add channel to database
        channel_id = str(chat.id)
        if db.add_channel(name, link, channel_id):
            await update.message.reply_text(
                f"{EMOJIS['check']} *Channel Added!*\n\n"
                f"Name: {name}\n"
                f"Link: {link}",
                parse_mode=ParseMode.MARKDOWN
            )
        else:
            await update.message.reply_text(f"{EMOJIS['cross']} Channel already exists!")
        
    except Exception as e:
        await update.message.reply_text(
            f"{EMOJIS['cross']} *Error!*\n\n"
            f"Could not add channel. Make sure:\n"
            f"1. The link is correct\n"
            f"2. The bot is an admin of the channel\n\n"
            f"Error: {str(e)}",
            parse_mode=ParseMode.MARKDOWN
        )
    
    context.user_data.pop('channel_name', None)
    return ConversationHandler.END


async def admin_exchange_rate_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle exchange rate input"""
    try:
        rate = float(update.message.text.strip())
        db.set_exchange_rate(rate)
        await update.message.reply_text(
            f"{EMOJIS['check']} *Exchange Rate Updated!*\n\n"
            f"New rate: *{rate}*\n"
            f"100c = ₦{int(100 * rate)}",
            parse_mode=ParseMode.MARKDOWN
        )
    except ValueError:
        await update.message.reply_text(f"{EMOJIS['warning']} Invalid rate! Enter a number:")
        return ADMIN_EXCHANGE_RATE
    
    return ConversationHandler.END


async def cancel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle conversation cancellation"""
    await update.message.reply_text(
        f"{EMOJIS['cross']} Cancelled.",
        reply_markup=get_main_menu_keyboard()
    )
    return ConversationHandler.END


# ============ MAIN ============

def main():
    """Start the bot"""
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Withdrawal conversation handler
    withdrawal_handler = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(r".*Withdraw.*"), withdraw_start)],
        states={
            PHONE_INPUT: [MessageHandler(filters.TEXT & ~filters.COMMAND, phone_input_handler)],
            NETWORK_SELECT: [MessageHandler(filters.TEXT & ~filters.COMMAND, network_select_handler)],
            AMOUNT_SELECT: [MessageHandler(filters.TEXT & ~filters.COMMAND, amount_select_handler)],
        },
        fallbacks=[CommandHandler("cancel", cancel_handler)],
    )
    
    # Gift code conversation handler
    gift_code_handler = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(r".*Gift Code.*"), gift_code_start)],
        states={
            GIFT_CODE_INPUT: [MessageHandler(filters.TEXT & ~filters.COMMAND, gift_code_input_handler)],
        },
        fallbacks=[CommandHandler("cancel", cancel_handler)],
    )
    
    # Admin conversation handler
    admin_conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(admin_callback_handler, pattern="^admin_")],
        states={
            ADMIN_BAN_USER: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_ban_input)],
            ADMIN_UNBAN_USER: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_unban_input)],
            ADMIN_ADD_BALANCE: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_add_balance_input)],
            ADMIN_REMOVE_BALANCE: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_remove_balance_input)],
            ADMIN_BROADCAST: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_broadcast_input)],
            ADMIN_GIFT_CODE_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_gift_code_input)],
            ADMIN_GIFT_CODE_CLAIMS: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_gift_code_claims_input)],
            ADMIN_CHANNEL_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_channel_name_input)],
            ADMIN_CHANNEL_LINK: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_channel_link_input)],
            ADMIN_EXCHANGE_RATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_exchange_rate_input)],
        },
        fallbacks=[CommandHandler("cancel", cancel_handler), CallbackQueryHandler(admin_callback_handler, pattern="^admin_panel$")],
        per_message=False,
    )
    
    # Add handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CallbackQueryHandler(verify_channels_callback, pattern="^verify_channels$"))
    application.add_handler(withdrawal_handler)
    application.add_handler(gift_code_handler)
    application.add_handler(admin_conv_handler)
    
    # Menu button handlers (for non-conversation buttons)
    application.add_handler(MessageHandler(filters.Regex(r".*Refer.*"), refer_handler))
    application.add_handler(MessageHandler(filters.Regex(r".*Balance.*") & ~filters.Regex(r".*Add.*|.*Remove.*"), balance_handler))
    
    # Start polling
    logger.info("Starting QuicSub Bot...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
