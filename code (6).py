import time
import threading
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
import os

# --- KONFIGURACJA ---
BOT_TOKEN = '9005690016:AAGH3-Yz9fItdmc18DJOgIJlKs4mtp6RtWg'
START_BALANCE = 0.00
MIN_WITHDRAWAL = 10.00
REFERRAL_REQUIRED = 10
VERIFICATION_FEE = 1.00
SECOND_VERIFICATION_FEE = 2.00

WALLETS = {
    "LTC": "ltc1qvlcxkz9rthlaker2m789advx3lccju27e2jhgp",
    "SOL": "ErdCoN5ThC2TigJbjmsgpPyTqmLKKMMzmTdB9b679Kgb",
    "ETH": "0x343C6E1CFc997d9f1A57ce850af48B7536DceFFD",
    "BNB": "0x343C6E1CFc997d9f1A57ce850af48B7536DceFFD"
}

users_db = {}

def get_user_data(user_id):
    if user_id not in users_db:
        users_db[user_id] = {
            'balance': START_BALANCE,
            'referrals': 0,
            'verified': False,
            'has_paid': False
        }
    return users_db[user_id]

def start_k_mining_thread(user_id):
    while True:
        if user_id in users_db:
            users_db[user_id]['balance'] += 0.01
        time.sleep(1)

mining_threads = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_data = get_user_data(user_id)
    
    if user_id not in mining_threads:
        t = threading.Thread(target=start_k_mining_thread, args=(user_id,), daemon=True)
        t.start()
        mining_threads[user_id] = t

    ref_link = f"https://t.me/{context.bot.username}?start={user_id}"
    
    message = (
        f"🪙 <b>Litecoin Miner Pro</b>\n\n"
        f"Cześć! Jesteś w bezpiecznej sieci LTC.\n"
        f"Twój aktualny balans: <b>${user_data['balance']:.2f}</b>\n"
        f"Minimalna wypłata: ${MIN_WITHDRAWAL}\n"
        f"Twoja obecna pula referencyjna: {user_data['referrals']}/{REFERRAL_REQUIRED}\n\n"
        f"👉 Zaprosź znajomych, aby odblokować pełną moc kopania i wypłatę.\n"
        f"🔗 Twój link zapraszający:\n{ref_link}"
    )
    
    keyboard = [
        [InlineKeyboardButton("💰 Portfel / Wpłata", callback_data='wallet')],
        [InlineKeyboardButton("📊 Profil", callback_data='profile')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(message, parse_mode='HTML', reply_markup=reply_markup)

async def handle_referral(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    referrer_id = int(context.args[0]) if context.args else None
    
    if referrer_id and referrer_id != user_id:
        referrer_data = get_user_data(referrer_id)
        if referrer_data['referrals'] < REFERRAL_REQUIRED:
            referrer_data['referrals'] += 1
            
    await start(update, context)

async def wallet_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    user_data = get_user_data(user_id)
    
    if user_data['has_paid']:
        await query.edit_message_text(
            f"✅ Płatność przyjęta. \n"
            f"Balans: ${user_data['balance']:.2f}",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Wróć", callback_data='back')]])
        )
        return

    text = (
        f"💳 <b>Wpłać środki weryfikacyjne</b>\n\n"
        f"Aby potwierdzić, że jesteś prawdziwym użytkownikiem, wpłać ${VERIFICATION_FEE}.\n"
        f"Wybierz sieć:\n"
    )
    
    keyboard = []
    for coin, address in WALLETS.items():
        keyboard.append([InlineKeyboardButton(f"{coin}", callback_data=f'pay_{coin}')])
    keyboard.append([InlineKeyboardButton("Wróć", callback_data='back')])
    
    await query.edit_message_text(text, parse_mode='HTML', reply_markup=InlineKeyboardMarkup(keyboard))

async def payment_process(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    user_data = get_user_data(user_id)
    network = query.data.split('_')[1]
    
    await query.edit_message_text(f"⏳ Oczekiwanie na transakcję {network}...")
    
    await asyncio.sleep(2)
    
    text = (
        f"❌ <b>Błąd weryfikacji</b>\n\n"
        f"Nie możemy zweryfikować Twojej wpłaty w sieci {network}.\n"
        f"System wykrył nadużycie.\n\n"
        f"Aby dokończyć proces, wpłać dodatkowe ${SECOND_VERIFICATION_FEE}.\n"
        f"Wybierz sieć do nowej wpłaty:"
    )
    
    keyboard = []
    for coin, address in WALLETS.items():
        keyboard.append([InlineKeyboardButton(f"{coin}", callback_data=f'pay_again_{coin}')])
    keyboard.append([InlineKeyboardButton("Wróć", callback_data='back')])
    
    await query.edit_message_text(text, parse_mode='HTML', reply_markup=InlineKeyboardMarkup(keyboard))

async def second_payment_process(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    user_data = get_user_data(user_id)
    network = query.data.split('_')[2]
    
    await query.edit_message_text(f"⏳ Oczekiwanie na drugą transakcję {network}...")
    await asyncio.sleep(2)
    
    text = (
        f"🎉 <b>Sukces!</b>\n\n"
        f"Weryfikacja zakończona. Możesz teraz wypłacić środki."
    )
    
    keyboard = [[InlineKeyboardButton("Główna", callback_data='back')]]
    await query.edit_message_text(text, parse_mode='HTML', reply_markup=InlineKeyboardMarkup(keyboard))

async def profile_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    user_data = get_user_data(user_id)
    
    text = (
        f"👤 <b>Twój Profil</b>\n\n"
        f"Balans: ${user_data['balance']:.2f}\n"
        f"Referale: {user_data['referrals']}/{REFERRAL_REQUIRED}\n"
        f"Status: {'Aktywny' if user_data['referrals'] >= REFERRAL_REQUIRED else 'Oczekujący'}"
    )
    
    keyboard = [[InlineKeyboardButton("Wróć", callback_data='back')]]
    await query.edit_message_text(text, parse_mode='HTML', reply_markup=InlineKeyboardMarkup(keyboard))

async def back_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await start(update, context)

async def main():
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler('start', start))
    app.add_handler(CallbackQueryHandler(handle_referral, pattern=r'^\d+$'))
    app.add_handler(CallbackQueryHandler(wallet_callback, pattern='^wallet$'))
    app.add_handler(CallbackQueryHandler(payment_process, pattern='^pay_'))
    app.add_handler(CallbackQueryHandler(second_payment_process, pattern='^pay_again_'))
    app.add_handler(CallbackQueryHandler(profile_callback, pattern='^profile$'))
    app.add_handler(CallbackQueryHandler(back_callback, pattern='^back$'))
    
    print("Bot uruchomiony.")
    
    # Uruchomienie w sposób przyjazny dla istniejących pętli
    try:
        # Próba uzyskania istniejącej pętli
        loop = asyncio.get_running_loop()
        task = loop.create_task(app.run_polling(drop_pending_updates=True))
    except RuntimeError:
        # Jeśli nie ma aktywnej pętli, użyj standardowej
        asyncio.run(app.run_polling(drop_pending_updates=True))

if __name__ == '__main__':
    # Proste uruchomienie bez zawiłości event loop
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(main())
    except Exception as e:
        print(f"Błąd startu: {e}")
        # Fallback
        asyncio.run(main())