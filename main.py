import os
import telebot
from telebot import types
import random
from flask import Flask, request

TOKEN = os.getenv("TOKEN")
bot = telebot.TeleBot(TOKEN)
server = Flask(__name__)

games = {}
ITEMS = ['🚗', '📱', '💻', '⌚', '🏠', '🔑', '📦', '📷']

def create_board():
    board = ITEMS * 2
    random.shuffle(board)
    return board

def get_markup(game):
    markup = types.InlineKeyboardMarkup(row_width=4)
    buttons = []
    for i in range(16):
        state = game['status'][i]
        text = "✅" if state == 'matched' else (game['board'][i] if state == 'revealed' else "❓")
        buttons.append(types.InlineKeyboardButton(text, callback_data=f"mem_{i}"))
    for i in range(0, 16, 4):
        markup.row(*buttons[i:i+4])
    return markup

@bot.message_handler(func=lambda message: message.text and message.text.script() == 'ذاكره')
def start_game(msg):
    chat_id = msg.chat.id
    games[chat_id] = {
        'board': create_board(),
        'status': ['hidden'] * 16,
        'first_choice': None,
        'wrong_pair': None,
        'matches': 0,
        'moves': 0
    }
    bot.reply_to(msg, "🧠 مرحباً بك في لعبة الذاكرة!\nاختر مربطين متطابقين من الإيموجيات غير الحية:", reply_markup=get_markup(games[chat_id]))

@bot.callback_query_handler(func=lambda call: call.data.startswith("mem_"))
def handle_memory(call):
    chat_id = call.message.chat.id
    if chat_id not in games:
        bot.answer_callback_query(call.id, "ابدأ لعبة جديدة باستخدام /game")
        return
    game = games[chat_id]
    idx = int(call.data.split('_')[1])
    
    if game['status'][idx] in ['matched', 'revealed']:
        bot.answer_callback_query(call.id, "هذا المربع مفتوح مسبقاً!")
        return
        
    if game['wrong_pair']:
        w1, w2 = game['wrong_pair']
        game['status'][w1] = 'hidden'
        game['status'][w2] = 'hidden'
        game['wrong_pair'] = None
        
    game['status'][idx] = 'revealed'
    
    if game['first_choice'] is None:
        game['first_choice'] = idx
        bot.edit_message_reply_markup(chat_id, call.message.message_id, reply_markup=get_markup(game))
        bot.answer_callback_query(call.id, "اختر المربع الثاني...")
    else:
        first = game['first_choice']
        game['moves'] += 1
        
        if game['board'][first] == game['board'][idx]:
            game['status'][first] = 'matched'
            game['status'][idx] = 'matched'
            game['matches'] += 1
            game['first_choice'] = None
            bot.answer_callback_query(call.id, "رائع! تطابق صحيح 🎉")
            
            if game['matches'] == 8:
                bot.edit_message_text(f"🏆 مبروك! لقد فزت في اللعبة خلال {game['moves']} حركة!", chat_id, call.message.message_id)
                del games[chat_id]
                return
        else:
            game['status'][idx] = 'revealed'
            game['wrong_pair'] = (first, idx)
            game['first_choice'] = None
            bot.answer_callback_query(call.id, "خطأ! حاول مرة أخرى ❌")
            
        bot.edit_message_reply_markup(chat_id, call.message.message_id, reply_markup=get_markup(game))

# مسار استقبال التحديثات من تيليجرام
@server.route(f'/{TOKEN}', methods=['POST'])
def redirect_message():
    json_string = request.get_data().decode('utf-8')
    update = telebot.types.Update.de_json(json_string)
    bot.process_new_updates([update])
    return "!", 200

@server.route('/')
def webhook():
    bot.remove_webhook()
    render_url = os.getenv('RENDER_EXTERNAL_URL')
    if render_url:
	bot.set_webhook(url=f'{render_url}/{TOKEN}')
    return "Bot is running!", 200

if __name__ == "__main__":
    server.run(host="0.0.0.0", port=int(os.environ.get('PORT', 5000)))
