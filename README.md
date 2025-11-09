# Zerodha F&O Trading Bot

This Python script connects to the Zerodha Kite API to automate a specific trading strategy for F&O stocks.

## Trading Strategy

The bot scans F&O stocks on a 15-minute timeframe and executes a sell order when the following conditions are met:

1.  A 15-minute candle closes below the 20-period Simple Moving Average (SMA).
2.  The 5-period Exponential Moving Average (EMA) crosses below the 20 SMA in the same candle.
3.  The next candle is green but also closes below the 20 SMA.

If these conditions are met, the script will:

-   Place a sell order for 1 quantity below the low of the signal candles.
-   Set a stop-loss at the high of the signal candles.
-   Set a take-profit at twice the stop-loss distance.
-   The trade is ignored if the stop-loss is more than 10 points.

## Setup and Usage

### 1. Prerequisites

-   Python 3.x
-   A Zerodha Kite API account

### 2. Installation

1.  Clone this repository:
    ```bash
    git clone <repository-url>
    cd <repository-directory>
    ```
2.  Install the required Python libraries:
    ```bash
    pip install -r requirements.txt
    ```

### 3. Configuration

1.  Open the `config.py` file.
2.  Replace `"YOUR_API_KEY"` and `"YOUR_API_SECRET"` with your actual Zerodha API key and secret.

### 4. Running the Bot

1.  Run the `main.py` script:
    ```bash
    python main.py
    ```
2.  The script will print a login URL to the console. Open this URL in your browser and log in to your Zerodha account.
3.  After successful login, you will be redirected to a URL containing a `request_token`. Copy this token.
4.  Paste the `request_token` into the terminal when prompted by the script.

The bot will then start running and scanning for trading opportunities.

## Disclaimer

This script is for educational purposes only. Use it at your own risk. The author is not responsible for any financial losses.
