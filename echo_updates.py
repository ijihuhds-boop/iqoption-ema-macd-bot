
import os, asyncio
from dotenv import load_dotenv
from telegram import Bot

load_dotenv()
token = os.getenv('TELEGRAM_BOT_TOKEN')
bot = Bot(token)

async def main():
    updates = await bot.get_updates(offset=None, timeout=10)
    if updates:
        u = updates[-1]
        chat = u.effective_chat
        print('Last chat id:', chat.id, '| type:', chat.type)
        print('Name:', getattr(chat, 'title', None) or f"{getattr(chat, 'first_name', '')} {getattr(chat, 'last_name','')}".strip())
    else:
        print('No updates. Send a message to your bot first.')

if __name__ == '__main__':
    asyncio.run(main())
