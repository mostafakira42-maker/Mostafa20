import requests
from bs4 import BeautifulSoup
import json
import telegram
from telegram.ext import Application, CommandHandler
import asyncio
import schedule
import time
import threading
from datetime import datetime

# إعدادات تيليجرام (عدلها ببياناتك)
TELEGRAM_TOKEN = 'PUT-YOUR-TOKEN-HERE'  # ضع التوكن من @BotFather
SITE_URL = 'https://scu.eg/الأخبار/'
STATE_FILE = 'last_articles.json'

# إعداد البوت
application = Application.builder().token(TELEGRAM_TOKEN).build()

def load_last_articles():
    try:
        with open(STATE_FILE, 'r', encoding='utf-8') as f:
            return set(json.load(f))
    except FileNotFoundError:
        return set()

def save_last_articles(articles):
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(list(articles), f, ensure_ascii=False, indent=4)

def fetch_articles():
    try:
        response = requests.get(SITE_URL)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        articles = []
        title_elements = soup.find_all('h3')
        for elem in title_elements[:10]:
            title = elem.get_text(strip=True)
            link = elem.find('a')
            if link:
                full_link = link.get('href')
                if full_link.startswith('/'):
                    full_link = 'https://scu.eg' + full_link
                articles.append({'title': title, 'url': full_link})
        if not articles:
            links = soup.find_all('a', href=True)
            for link in links[:10]:
                if 'news' in link.get('href', '').lower() or len(link.get_text(strip=True)) > 10:
                    articles.append({'title': link.get_text(strip=True), 'url': link['href']})
        return [(a['title'], a['url']) for a in articles]
    except Exception as e:
        print(f'خطأ في جلب الأخبار: {e}')
        return []

async def send_notification(chat_id, new_articles):
    if not new_articles:
        return
    message = f'أخبار جديدة من SCU - {datetime.now().strftime("%Y-%m-%d %H:%M")}\n\n'
    for title, url in new_articles:
        message += f'- {title}\n  رابط: {url}\n\n'
    try:
        await application.bot.send_message(chat_id=chat_id, text=message)
        print(f'تم إرسال إشعار بـ {len(new_articles)} خبر جديد إلى {chat_id}.')
    except Exception as e:
        print(f'خطأ في الإرسال إلى {chat_id}: {e}')

async def start(update, context):
    chat_id = update.message.chat_id
    articles = fetch_articles()
    if articles:
        latest_article = articles[0]
        message = f'آخر خبر من SCU:\n\n- {latest_article[0]}\n  رابط: {latest_article[1]}'
        await context.bot.send_message(chat_id=chat_id, text=message)
    else:
        await context.bot.send_message(chat_id=chat_id, text='مفيش أخبار متاحة حاليًا.')

def check_for_new_articles():
    print(f'التحقق في {datetime.now().strftime("%Y-%m-%d %H:%M")}')
    last_articles = load_last_articles()
    current_articles = fetch_articles()
    current_set = set(current_articles)
    new_articles = [(title, url) for title, url in current_articles if (title, url) not in last_articles]
    if new_articles:
        print(f'وجد {len(new_articles)} خبر جديد!')
        asyncio.run_coroutine_threadsafe(send_notification(CHAT_ID, new_articles), application.loop)
        last_articles.update(new_articles)
        save_last_articles(last_articles)
    else:
        print('مفيش أخبار جديدة.')

def run_scheduler():
    schedule.every(1).hours.do(check_for_new_articles)
    while True:
        schedule.run_pending()
        time.sleep(60)

async def main():
    application.add_handler(CommandHandler('start', start))
    await application.initialize()
    await application.start()
    await application.updater.start_polling()
    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()
    try:
        while True:
            await asyncio.sleep(3600)
    except KeyboardInterrupt:
        await application.stop()
        await application.updater.stop()

if __name__ == '__main__':
    CHAT_ID = 'PUT-YOUR-CHAT-ID-HERE'
    asyncio.run(main())
