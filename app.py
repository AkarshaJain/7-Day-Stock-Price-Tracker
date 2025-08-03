import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import os

# Configure the page
st.set_page_config(
    page_title="Stock Price Tracker",
    page_icon="📈",
    layout="wide"
)

# Title and description
st.title("📈 7-Day Stock Price Tracker")
st.markdown("Enter a stock symbol to view the last 7 days of price data and trends.")

# API configuration
API_KEY = os.getenv("TWELVE_DATA_API_KEY", "demo")
BASE_URL = "https://api.twelvedata.com"

def fetch_stock_data(symbol, days=7):
    """
    Fetch stock data from Twelve Data API for the specified number of days
    """
    try:
        # Calculate the date range for the last 7 days
        end_date = datetime.now().strftime("%Y-%m-%d")
        start_date = (datetime.now() - timedelta(days=days+2)).strftime("%Y-%m-%d")
        
        # API endpoint for time series data
        url = f"{BASE_URL}/time_series"
        params = {
            "symbol": symbol.upper(),
            "interval": "1day",
            "start_date": start_date,
            "end_date": end_date,
            "apikey": API_KEY,
            "format": "JSON"
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        # Check for API errors
        if "status" in data and data["status"] == "error":
            return None, data.get("message", "Unknown API error")
        
        if "values" not in data or not data["values"]:
            return None, f"No data found for symbol {symbol}"
        
        # Convert to DataFrame
        df = pd.DataFrame(data["values"])
        
        # Convert data types
        df["datetime"] = pd.to_datetime(df["datetime"])
        numeric_columns = ["open", "high", "low", "close", "volume"]
        for col in numeric_columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        
        # Sort by date (newest first) and limit to last 7 days
        df = df.sort_values("datetime", ascending=False).head(days)
        df = df.sort_values("datetime", ascending=True)  # Sort ascending for chart
        
        return df, None
        
    except requests.exceptions.RequestException as e:
        return None, f"Network error: {str(e)}"
    except Exception as e:
        return None, f"Error fetching data: {str(e)}"

def display_stock_metrics(df, symbol):
    """
    Display key stock metrics in a formatted layout
    """
    if df.empty:
        st.error("No data available to display metrics")
        return
    
    latest_data = df.iloc[-1]  # Most recent day
    previous_data = df.iloc[-2] if len(df) > 1 else latest_data
    
    # Calculate price change
    price_change = latest_data["close"] - previous_data["close"]
    price_change_pct = (price_change / previous_data["close"]) * 100
    
    # Display metrics in columns
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="Current Price",
            value=f"${latest_data['close']:.2f}",
            delta=f"{price_change:+.2f} ({price_change_pct:+.1f}%)"
        )
    
    with col2:
        st.metric(
            label="Day's High",
            value=f"${latest_data['high']:.2f}"
        )
    
    with col3:
        st.metric(
            label="Day's Low",
            value=f"${latest_data['low']:.2f}"
        )
    
    with col4:
        volume_formatted = f"{latest_data['volume']:,.0f}" if pd.notna(latest_data['volume']) else "N/A"
        st.metric(
            label="Volume",
            value=volume_formatted
        )

def create_stock_chart(df, symbol):
    """
    Create an interactive candlestick chart using Plotly
    """
    if df.empty:
        st.error("No data available to create chart")
        return
    
    # Create candlestick chart
    fig = go.Figure(data=go.Candlestick(
        x=df['datetime'],
        open=df['open'],
        high=df['high'],
        low=df['low'],
        close=df['close'],
        name=symbol.upper()
    ))
    
    # Update layout
    fig.update_layout(
        title=f"{symbol.upper()} - 7-Day Price Chart",
        xaxis_title="Date",
        yaxis_title="Price ($)",
        height=500,
        showlegend=False,
        xaxis_rangeslider_visible=False
    )
    
    # Format x-axis
    fig.update_xaxes(
        tickformat="%b %d",
        tickangle=45
    )
    
    st.plotly_chart(fig, use_container_width=True)

def display_data_table(df, symbol):
    """
    Display the raw data in a formatted table
    """
    if df.empty:
        st.error("No data available to display table")
        return
    
    # Prepare data for display
    display_df = df.copy()
    display_df['Date'] = display_df['datetime'].dt.strftime('%Y-%m-%d')
    display_df['Open'] = display_df['open'].round(2)
    display_df['High'] = display_df['high'].round(2)
    display_df['Low'] = display_df['low'].round(2)
    display_df['Close'] = display_df['close'].round(2)
    display_df['Volume'] = display_df['volume'].fillna(0).astype(int)
    
    # Select and reorder columns
    table_df = display_df[['Date', 'Open', 'High', 'Low', 'Close', 'Volume']].copy()
    table_df = table_df.sort_values('Date', ascending=False)  # Show newest first
    
    st.subheader(f"{symbol.upper()} - 7-Day Data Table")
    st.dataframe(table_df, use_container_width=True, hide_index=True)

# Main application interface
def main():
    # Stock symbol input
    col1, col2 = st.columns([3, 1])
    
    with col1:
        symbol = st.text_input(
            "Enter Stock Symbol (e.g., AAPL, GOOGL, TSLA)",
            value="",
            placeholder="AAPL"
        ).strip().upper()
    
    with col2:
        st.write("")  # Add some spacing
        fetch_button = st.button("Fetch Data", type="primary")
    
    # Fetch and display data when button is clicked or symbol is entered
    if fetch_button and symbol:
        if len(symbol) < 1 or len(symbol) > 10:
            st.error("Please enter a valid stock symbol (1-10 characters)")
            return
        
        # Show loading spinner
        with st.spinner(f"Fetching data for {symbol}..."):
            df, error = fetch_stock_data(symbol)
        
        if error:
            st.error(f"Error: {error}")
            if "API key" in error.lower():
                st.info("💡 Make sure your Twelve Data API key is properly configured in the environment variables.")
        else:
            if df is not None and not df.empty:
                st.success(f"Successfully fetched data for {symbol}")
                
                # Display metrics
                display_stock_metrics(df, symbol)
                
                # Add spacing
                st.markdown("---")
                
                # Display chart
                create_stock_chart(df, symbol)
                
                # Add spacing
                st.markdown("---")
                
                # Display data table
                display_data_table(df, symbol)
                
            else:
                st.warning(f"No data found for symbol {symbol}")
    
    elif symbol and not fetch_button:
        st.info("Click 'Fetch Data' to retrieve stock information")
    
    # Add footer with API information
    st.markdown("---")
    st.markdown("**Data Source:** Twelve Data API | **Update Frequency:** Daily")
    
    # API key status
    if API_KEY == "demo":
        st.warning("⚠️ Using demo API key. For production use, set TWELVE_DATA_API_KEY environment variable.")
    else:
        st.info("✅ Using configured API key")

if __name__ == "__main__":
    main()
