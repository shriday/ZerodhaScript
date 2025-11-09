import datetime as dt
import logging
import os
import sys
import time

import numpy as np
import pandas as pd
from kiteconnect import KiteConnect

import config

logging.basicConfig(level=logging.INFO)


def get_fno_stocks():
    """
    Returns a list of F&O stocks.
    Note: This is a sample list. For a complete and up-to-date list,
    refer to the NSE website.
    """
    return [
        "ACC", "ADANIENT", "ADANIPORTS", "AMBUJACEM", "APOLLOHOSP", "APOLLOTYRE",
        "ASHOKLEY", "ASIANPAINT", "AUROPHARMA", "AXISBANK", "BAJAJ-AUTO",
        "BAJAJFINSV", "BAJFINANCE", "BALKRISIND", "BANDHANBNK", "BANKBARODA",
        "BATAINDIA", "BEL", "BERGEPAINT", "BHARATFORG", "BHARTIARTL", "BHEL",
        "BIOCON", "BOSCHLTD", "BPCL", "BRITANNIA", "CADILAHC", "CANBK",
        "CHOLAFIN", "CIPLA", "COALINDIA", "COFORGE", "COLPAL", "CONCOR",
        "CUMMINSIND", "DABUR", "DIVISLAB", "DLF", "DRREDDY", "EICHERMOT",
        "ESCORTS", "EXIDEIND", "FEDERALBNK", "GAIL", "GLENMARK", "GMRINFRA",
        "GODREJCP", "GODREJPROP", "GRASIM", "HAVELLS", "HCLTECH", "HDFC",
        "HDFCBANK", "HDFCLIFE", "HEROMOTOCO", "HINDALCO", "HINDPETRO",
        "HINDUNILVR", "ICICIBANK", "ICICIGI", "ICICIPRULI", "IDEA", "IDFCFIRSTB",
        "IGL", "INDIGO", "INDUSINDBK", "INFY", "IOC", "ITC", "JINDALSTEL",
        "JSWSTEEL", "JUBLFOOD", "KOTAKBANK", "L&TFH", "LICHSGFIN", "LT",
        "LUPIN", "M&M", "M&MFIN", "MANAPPURAM", "MARICO", "MARUTI",
        "MCDOWELL-N", "MFSL", "MGL", "MINDTREE", "MOTHERSUMI", "MRF",
        "MUTHOOTFIN", "NATIONALUM", "NAUKRI", "NESTLEIND", "NMDC", "NTPC",
        "ONGC", "PAGEIND", "PEL", "PETRONET", "PFC", "PIDILITIND", "PIIND",
        "PNB", "POWERGRID", "PVR", "RAMCOCEM", "RBLBANK", "RECLTD", "RELIANCE",
        "SAIL", "SBILIFE", "SBIN", "SHREECEM", "SIEMENS", "SRF", "SRTRANSFIN",
        "SUNPHARMA", "SUNTV", "TATACHEM", "TATACONSUM", "TATAMOTORS",
        "TATAPOWER", "TATASTEEL", "TCS", "TECHM", "TITAN", "TORNTPHARM",
        "TORNTPOWER", "TVSMOTOR", "UBL", "ULTRACEMCO", "UPL", "VEDL",
        "VOLTAS", "WIPRO", "ZEEL"
    ]


def get_historical_data(instrument_token):
    """
    Fetches 15-minute historical data for a given instrument.

    Args:
        instrument_token: The instrument token of the stock.

    Returns:
        A pandas DataFrame with the historical data.
    """
    try:
        to_date = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        from_date = (dt.datetime.now() - dt.timedelta(days=30)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        data = kite.historical_data(
            instrument_token, from_date, to_date, "15minute"
        )
        return pd.DataFrame(data)
    except Exception as e:
        logging.error(f"Error fetching historical data: {e}")
        return pd.DataFrame()


def calculate_indicators(data):
    """
    Calculates the 5-period EMA and 20-period SMA for the given data.

    Args:
        data: A pandas DataFrame with the historical data.

    Returns:
        The DataFrame with the calculated indicators.
    """
    data["ema5"] = data["close"].ewm(span=5, adjust=False).mean()
    data["sma20"] = data["close"].rolling(window=20).mean()
    return data


def place_order(tradingsymbol, price, stop_loss_points, take_profit_points):
    """
    Places a Bracket Order for the given instrument.

    Args:
        tradingsymbol: The trading symbol of the stock.
        price: The price at which to place the order.
        stop_loss_points: The stop-loss in points.
        take_profit_points: The take-profit in points.
    """
    try:
        order_id = kite.place_order(
            variety=kite.VARIETY_BO,
            exchange=kite.EXCHANGE_NSE,
            tradingsymbol=tradingsymbol,
            transaction_type=kite.TRANSACTION_TYPE_SELL,
            quantity=1,
            product=kite.PRODUCT_MIS,
            order_type=kite.ORDER_TYPE_LIMIT,
            price=price,
            stoploss=stop_loss_points,
            squareoff=take_profit_points,
        )
        logging.info(f"Order placed for {tradingsymbol} with order_id: {order_id}")
    except Exception as e:
        logging.error(f"Error placing order for {tradingsymbol}: {e}")


def main():
    """
    Main function to run the trading logic.
    """
    global kite
    kite = KiteConnect(api_key=config.API_KEY)

    # Get request_token from the login URL
    logging.info(f"Login URL: {kite.login_url()}")
    request_token = input("Enter the request_token: ")

    # Generate session and get access_token
    try:
        data = kite.generate_session(request_token, api_secret=config.API_SECRET)
        kite.set_access_token(data["access_token"])
    except Exception as e:
        logging.error(f"Error generating session: {e}")
        sys.exit(1)

    fno_stocks = get_fno_stocks()
    processed_stocks = {}

    while True:
        for stock in fno_stocks:
            try:
                instrument_token = kite.quote("NSE:" + stock)[stock]["instrument_token"]
                data = get_historical_data(instrument_token)
                if data.empty or len(data) < 21:
                    continue

                data = calculate_indicators(data)

                # Analyze the most recently closed candle (-2) and the one before it (-3)
                i = len(data) - 2
                prev_i = len(data) - 3

                # Generate a unique key for the current signal to avoid reprocessing
                signal_key = f"{stock}_{data['date'][i]}"
                if signal_key in processed_stocks:
                    continue

                # Condition 1: Candle closes below 20 SMA
                if data["close"][i] < data["sma20"][i]:
                    # Condition 2: 5 EMA crosses below 20 SMA in the same candle
                    if data["ema5"][i] < data["sma20"][i] and data["ema5"][prev_i] > data["sma20"][prev_i]:
                        # Condition 3: Next candle is green and closes below 20 SMA
                        if data["close"][i + 1] > data["open"][i + 1] and data["close"][i + 1] < data["sma20"][i + 1]:

                            entry_price = min(data["low"][i], data["low"][i+1]) - 0.05
                            stop_loss_price = max(data["high"][i], data["high"][i + 1])

                            stop_loss_points = round(stop_loss_price - entry_price, 2)

                            if stop_loss_points > 10 or stop_loss_points <= 0:
                                continue

                            take_profit_points = round(stop_loss_points * 2, 2)

                            # Place the order
                            place_order(stock, entry_price, stop_loss_points, take_profit_points)
                            processed_stocks[signal_key] = True

            except Exception as e:
                logging.error(f"Error processing {stock}: {e}")

        # Sleep until the next 15-minute candle
        now = dt.datetime.now()
        next_run = now.replace(second=0, microsecond=0)
        if now.minute < 15:
            next_run = next_run.replace(minute=15)
        elif now.minute < 30:
            next_run = next_run.replace(minute=30)
        elif now.minute < 45:
            next_run = next_run.replace(minute=45)
        else:
            next_run = next_run.replace(hour=now.hour + 1, minute=0)

        sleep_time = (next_run - now).total_seconds()
        logging.info(f"Sleeping for {sleep_time} seconds until the next candle.")
        time.sleep(sleep_time)


if __name__ == "__main__":
    # A sample list of F&O stocks
    fno_stocks_list = [
        "NIFTY",
        "BANKNIFTY",
        "RELIANCE",
        "HDFCBANK",
        "INFY",
        "TCS",
        "ICICIBANK",
        "KOTAKBANK",
        "HDFC",
        "AXISBANK",
    ]
    main()
