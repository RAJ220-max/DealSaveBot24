import logging
import requests
from bs4 import BeautifulSoup
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, InputMediaVideo
)
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)
import re
import urllib.parse
import asyncio

TOKEN = "7762528345:AAHLxxhC_vJBrMLheiPXjw9IZwX--7Qed2M"
AFFILIATE_TAG = "amazonpric0c2-21"
CUELINKS_PUB_ID = "208307"
OWNER_ID = 5919948113  # ✅ Tumhara ID

logging.basicConfig(level=logging.INFO)

# 📌 User list memory me
users = set()

# ------------------- START -------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    users.add(user_id)

    keyboard = [
        [InlineKeyboardButton("🛍️ Product Name", callback_data='product_name')],
        [InlineKeyboardButton("🔗 Product Link", callback_data='product_link')],
        [InlineKeyboardButton("🖼️ Image of Product (coming soon)", callback_data='coming_soon')]
    ]
    await update.message.reply_text(
        "👋 Welcome to DealSaveBot!\n\n"
        "🔍 This bot helps you compare product prices from:\n"
        "✅ Amazon\n✅ Flipkart\n✅ Meesho\n✅ Snapdeal\n✅ Myntra\n✅ ShopClues\n\n"
        "📢 Join our Telegram Channel for latest deals: [DealSave1](https://t.me/DealSave1)\n\n"
        "🧠 Just give a product name or link to start!",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

    # Sponsored message after delay
    await asyncio.sleep(12)
    await update.message.reply_text(
        "🔔 *Sponsored Message* 🔔\n\n"
        "👉 Click here to check out amazing tech deals!",
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("🔥 VISIT SPONSOR 🔗", url="https://t.me/Amazon_ProductPriceTrackerBot")]]
        ),
        parse_mode='Markdown'
    )

# ------------------- ADMIN PANEL -------------------

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != OWNER_ID:
        await update.message.reply_text("⛔ You are not authorized to use this command.")
        return

    keyboard = [
        [InlineKeyboardButton("📢 Broadcast Message", callback_data='broadcast_text')],
        [InlineKeyboardButton("🖼️ Broadcast Image", callback_data='broadcast_image')],
        [InlineKeyboardButton("🎬 Broadcast Video", callback_data='broadcast_video')],
        [InlineKeyboardButton("👥 Total Users", callback_data='total_users')]
    ]
    await update.message.reply_text(
        "🧠 *Admin Panel* — Select an action 👇",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

# ------------------- BUTTON HANDLER -------------------

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data['mode'] = query.data

    # Product Name Mode
    if query.data == 'product_name':
        keyboard = [[InlineKeyboardButton("🔍 Product Name", callback_data='product_name')]]
        await query.message.reply_text(
            "📝 Please enter the product name:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    # Admin Buttons
    elif query.data == 'broadcast_text':
        context.user_data['broadcast_mode'] = 'text'
        await query.message.reply_text("✍️ Send the *text message* you want to broadcast.", parse_mode='Markdown')

    elif query.data == 'broadcast_image':
        context.user_data['broadcast_mode'] = 'image'
        await query.message.reply_text("🖼️ Send the *image* you want to broadcast.", parse_mode='Markdown')

    elif query.data == 'broadcast_video':
        context.user_data['broadcast_mode'] = 'video'
        await query.message.reply_text("🎬 Send the *video* you want to broadcast.", parse_mode='Markdown')

    elif query.data == 'total_users':
        await query.message.reply_text(f"👥 Total Users: {len(users)}")

    elif query.data in ['product_link', 'coming_soon']:
        await query.message.reply_text("🛠️ This feature is coming soon!")

# ------------------- BROADCAST HANDLER -------------------

async def handle_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != OWNER_ID:
        return  # ignore non-owner

    mode = context.user_data.get('broadcast_mode')
    if not mode:
        return

    sent_count = 0
    failed_count = 0

    if mode == 'text':
        text = update.message.text
        for uid in list(users):
            try:
                await context.bot.send_message(chat_id=uid, text=text)
                sent_count += 1
            except Exception:
                failed_count += 1

    elif mode == 'image' and update.message.photo:
        file_id = update.message.photo[-1].file_id
        caption = update.message.caption or ""
        for uid in list(users):
            try:
                await context.bot.send_photo(chat_id=uid, photo=file_id, caption=caption)
                sent_count += 1
            except Exception:
                failed_count += 1

    elif mode == 'video' and update.message.video:
        file_id = update.message.video.file_id
        caption = update.message.caption or ""
        for uid in list(users):
            try:
                await context.bot.send_video(chat_id=uid, video=file_id, caption=caption)
                sent_count += 1
            except Exception:
                failed_count += 1

    await update.message.reply_text(
        f"✅ Broadcast Completed\n📤 Sent: {sent_count}\n❌ Failed: {failed_count}"
    )

    context.user_data['broadcast_mode'] = None

# ------------------- Generate Cuelinks Link -------------------

def cuelinks_affiliate_link(url: str) -> str:
    base = "https://linksredirect.com"
    return f"{base}/?pub_id={CUELINKS_PUB_ID}&url={urllib.parse.quote_plus(url)}"

# ------------------- USER MESSAGE HANDLER -------------------

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    users.add(user_id)

    # Check if broadcast mode is active (for owner)
    if user_id == OWNER_ID and context.user_data.get('broadcast_mode'):
        await handle_broadcast(update, context)
        return

    text = update.message.text.strip()
    mode = context.user_data.get('mode')

    # ✅ UPDATED PART — Button added with message
    if not mode or mode in ['product_link', 'coming_soon']:
        keyboard = [
            [InlineKeyboardButton("🛍️ Product Name", callback_data='product_name')]
        ]
        await update.message.reply_text(
            "❗ This feature is not available yet.\n\n👇 Please tap *Product Name* below to continue:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        return

    if mode == 'product_name':
        product = urllib.parse.quote_plus(text)
        amazon_link = f"https://www.amazon.in/s?k={product}&tag={AFFILIATE_TAG}"
        flipkart_link = cuelinks_affiliate_link(f"https://www.flipkart.com/search?q={product}")
        meesho_link = cuelinks_affiliate_link(f"https://www.meesho.com/search?q={product}")
        snapdeal_link = cuelinks_affiliate_link(f"https://www.snapdeal.com/search?keyword={product}")
        myntra_link = cuelinks_affiliate_link(f"https://www.myntra.com/{urllib.parse.unquote_plus(product).replace(' ', '-')}")
        shopclues_link = cuelinks_affiliate_link(f"https://www.shopclues.com/search?q={product}")

        await update.message.reply_text(
            f"🔍 Price Comparison for: {urllib.parse.unquote_plus(product)}\n\n"
            f"🛒 Amazon:\n🔗 {amazon_link}\n\n"
            f"🛍️ Flipkart:\n🔗 {flipkart_link}\n\n"
            f"👜 Meesho:\n🔗 {meesho_link}\n\n"
            f"📦 Snapdeal:\n🔗 {snapdeal_link}\n\n"
            f"👗 Myntra:\n🔗 {myntra_link}\n\n"
            f"🧺 ShopClues:\n🔗 {shopclues_link}"
        )

        await update.message.reply_text(
            "📢 For latest deals & offers, join our Telegram Channel:\n👉 https://t.me/DealSave1"
        )

# ------------------- RUN BOT -------------------

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("admin", admin_panel))
app.add_handler(CallbackQueryHandler(button_handler))
app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, handle_message))
app.run_polling()
