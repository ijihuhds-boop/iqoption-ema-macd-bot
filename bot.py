
import asyncio
import os
from datetime import datetime
import pandas as pd
import pandas_ta as ta
import yfinance as yf
import pytz
from dotenv import load_dotenv

# Telegram (optional)
from telegram import Bot

# IQ Option (unofficial)
from iqoptionapi.stable_api import IQ_Option

load_dotenv()

# ---- ENV ----
IQ_EMAIL = os.getenv('IQ_EMAIL')
IQ_PASSWORD = os.getenv('IQ_PASSWORD')
IQ_BALANCE = os.getenv('IQ_BALANCE','PRACTICE')  # PRACTICE or REAL
EXECUTE_TRADES = os.getenv('EXECUTE_TRADES','false').lower() == 'true'
ORDER_AMOUNT = float(os.getenv('ORDER_AMOUNT','1'))
ORDER_DURATION_MIN = int(os.getenv('ORDER_DURATION_MIN','1'))

TIMEFRAME_MINUTES = int(os.getenv('TIMEFRAME_MINUTES','1'))
EMA_FAST = int(os.getenv('EMA_FAST','12'))
EMA_SLOW = int(os.getenv('EMA_SLOW','26'))
MACD_FAST = int(os.getenv('MACD_FAST','12'))
MACD_SLOW = int(os.getenv('MACD_SLOW','26'))
MACD_SIGNAL = int(os.getenv('MACD_SIGNAL','9'))
POLL_SECONDS = int(os.getenv('POLL_SECONDS','20'))

TZ_NAME = os.getenv('TZ','Asia/Muscat')
ACTIVE_DAYS = os.getenv('ACTIVE_DAYS','Mon-Fri')
ACTIVE_START_HOUR = int(os.getenv('ACTIVE_START_HOUR','8'))
ACTIVE_END_HOUR = int(os.getenv('ACTIVE_END_HOUR','22'))

BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')
LANG = os.getenv('LANG','ar').lower()

PAIR_TICKER = 'EURUSD=X'
tz = pytz.timezone(TZ_NAME)

tbot = Bot(BOT_TOKEN) if BOT_TOKEN and CHAT_ID else None

# ---- Helpers ----
async def notify(text: str):
    if tbot:
        try:
            await tbot.send_message(chat_id=CHAT_ID, text=text)
        except Exception as e:
            print('Telegram error:', e)

def in_active_window(now_local):
    wd = now_local.strftime('%a')  # Mon..Sun
    if ACTIVE_DAYS.lower() == 'mon-fri':
        if wd in ['Sat','Sun']:
            return False
    return ACTIVE_START_HOUR <= now_local.hour < ACTIVE_END_HOUR

def fetch_df(limit=500):
    interval = f"{TIMEFRAME_MINUTES}m"
    df = yf.download(PAIR_TICKER, period='1d', interval=interval, progress=False)
    if df.empty:
        return pd.DataFrame()
    df = df.rename(columns={'Open':'open','High':'high','Low':'low','Close':'close','Volume':'volume'})
    df.index = pd.to_datetime(df.index, utc=True)
    return df.tail(limit)

def compute_signals(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out['ema_fast'] = ta.ema(out['close'], length=EMA_FAST)
    out['ema_slow'] = ta.ema(out['close'], length=EMA_SLOW)
    macd = ta.macd(out['close'], fast=MACD_FAST, slow=MACD_SLOW, signal=MACD_SIGNAL)
    out['macd'] = macd.iloc[:,0]
    out['macd_signal'] = macd.iloc[:,1]
    out['ema_cross_up'] = (out['ema_fast'] > out['ema_slow']) & (out['ema_fast'].shift(1) <= out['ema_slow'].shift(1))
    out['ema_cross_down'] = (out['ema_fast'] < out['ema_slow']) & (out['ema_fast'].shift(1) >= out['ema_slow'].shift(1))
    out['buy_signal'] = out['ema_cross_up'] & (out['macd'] > out['macd_signal'])
    out['sell_signal'] = out['ema_cross_down'] & (out['macd'] < out['macd_signal'])
    return out

# ---- IQ Option session ----
iq = None

def iq_connect():
    global iq
    if not IQ_EMAIL or not IQ_PASSWORD:
        print('IQ credentials missing'); return False
    iq = IQ_Option(IQ_EMAIL, IQ_PASSWORD)
    iq.connect()
    if not iq.check_connect():
        print('IQ connect failed'); return False
    try:
        if IQ_BALANCE.upper() in ['PRACTICE','REAL']:
            iq.change_balance(IQ_BALANCE.upper())
    except Exception as e:
        print('balance change error:', e)
    print('IQ connected with', IQ_BALANCE)
    return True

def iq_place_option(action: str, duration_min: int, amount: float):
    try:
        check, order_id = iq.buy(amount, 'EURUSD', action, duration_min)
        return check, order_id
    except Exception as e:
        print('buy error:', e)
        return False, None

# ---- Main loop ----
async def main():
    if EXECUTE_TRADES:
        iq_connect()

    last_alert_bar = None

    while True:
        try:
            now_local = datetime.now(tz)
            if not in_active_window(now_local):
                await asyncio.sleep(POLL_SECONDS); continue

            df = fetch_df(limit=500)
            if df.empty or len(df) < 50:
                await asyncio.sleep(POLL_SECONDS); continue

            sig_df = compute_signals(df)
            last = sig_df.iloc[-1]
            bar_time = sig_df.index[-1]
            new_bar = (bar_time != last_alert_bar)

            price = float(last['close'])
            ts_text = bar_time.strftime('%Y-%m-%d %H:%M:%S UTC')

            if new_bar and last['buy_signal']:
                text = f"🔔 إشارة شراء (CALL) EUR/USD @ {price:.5f}\nفاصل: {TIMEFRAME_MINUTES} دقيقة\nالوقت: {ts_text}" if LANG=='ar' else f"🔔 BUY (CALL) EUR/USD @ {price:.5f}\nTF: {TIMEFRAME_MINUTES}m\nTime: {ts_text}"
                await notify(text)
                last_alert_bar = bar_time
                if EXECUTE_TRADES and iq and iq.check_connect():
                    ok, oid = iq_place_option('call', ORDER_DURATION_MIN, ORDER_AMOUNT)
                    await notify('✅ تم تنفيذ صفقة CALL' if ok else '❌ فشل تنفيذ صفقة CALL')

            if new_bar and last['sell_signal']:
                text = f"🔔 إشارة بيع (PUT) EUR/USD @ {price:.5f}\nفاصل: {TIMEFRAME_MINUTES} دقيقة\nالوقت: {ts_text}" if LANG=='ar' else f"🔔 SELL (PUT) EUR/USD @ {price:.5f}\nTF: {TIMEFRAME_MINUTES}m\nTime: {ts_text}"
                await notify(text)
                last_alert_bar = bar_time
                if EXECUTE_TRADES and iq and iq.check_connect():
                    ok, oid = iq_place_option('put', ORDER_DURATION_MIN, ORDER_AMOUNT)
                    await notify('✅ تم تنفيذ صفقة PUT' if ok else '❌ فشل تنفيذ صفقة PUT')

        except Exception as e:
            print('Loop error:', e)

        await asyncio.sleep(POLL_SECONDS)

if __name__ == '__main__':
    asyncio.run(main())
