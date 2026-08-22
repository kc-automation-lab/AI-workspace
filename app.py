import streamlit as st
import pandas as pd
import sqlite3
import requests

# 1. Page Configuration
st.set_page_config(page_title="Mutual Fund Analyzer", layout="wide")

# 2. Helper Functions
def load_data():
    """Extracts the fund list from the local SQLite database."""
    try:
        conn = sqlite3.connect("fund_data.db")
        df = pd.read_sql("SELECT * FROM scheme_master", conn)
        conn.close()
        return df
    except Exception as e:
        st.error(f"Failed to load data. Ensure fund_data.db exists. Error: {e}")
        return pd.DataFrame()

def calculate_fund_metrics(scheme_code):
    """Fetches historical NAV and computes return metrics."""
    url = f"https://api.mfapi.in/mf/{scheme_code}"
    try:
        response = requests.get(url).json()
        if "data" not in response or not response["data"]:
            return None
        
        # Load NAV history into pandas for time-series math
        df = pd.DataFrame(response["data"])
        df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
        df["nav"] = df["nav"].astype(float)
        
        # Sort chronologically (latest date first)
        df = df.sort_values("date", ascending=False).reset_index(drop=True)
        latest_nav = df.loc[0, "nav"]
        latest_date = df.loc[0, "date"]
        
        def get_cagr(years):
            target_date = latest_date - pd.DateOffset(years=years)
            past_df = df[df["date"] <= target_date]
            if past_df.empty:
                return "N/A"
            past_nav = past_df.iloc[0]["nav"]
            cagr = ((latest_nav / past_nav) ** (1 / years) - 1) * 100
            return round(cagr, 2)

        return {
            "Latest NAV": f"₹{latest_nav:.2f}",
            "1-Year Return": f"{get_cagr(1)}%",
            "3-Year CAGR": f"{get_cagr(3)}%"
        }
    except Exception:
        return None

# 3. App Header
st.title("Mutual Fund Analyzer")
st.markdown("### Phase 2: Performance & Metrics Engine")

# 4. Load Data
df = load_data()

if not df.empty:
    st.write(f"Total schemes available: **{len(df):,}**")
    
    # Search Bar
    search_query = st.text_input("🔍 Search for a fund family or scheme (e.g., Nippon, Parag Parikh, HDFC):")
    
    if search_query:
        filtered_df = df[df["schemeName"].str.contains(search_query, case=False, na=False)]
        
        if not filtered_df.empty:
            selected_fund = st.selectbox("Select a fund to analyze:", filtered_df["schemeName"])
            
            if st.button("Calculate Performance"):
                scheme_code = filtered_df[filtered_df["schemeName"] == selected_fund]["schemeCode"].values[0]
                
                with st.spinner("Calculating historical metrics..."):
                    metrics = calculate_fund_metrics(scheme_code)
                    
                    if metrics:
                        st.markdown(f"#### Results for: {selected_fund}")
                        col1, col2, col3 = st.columns(3)
                        col1.metric("Latest NAV", metrics["Latest NAV"])
                        col2.metric("1-Year Return", metrics["1-Year Return"])
                        col3.metric("3-Year CAGR", metrics["3-Year CAGR"])
                    else:
                        st.error("Historical data could not be retrieved for this fund.")
        else:
            st.warning("No schemes match your search criteria.")
    else:
        st.dataframe(df.head(50), use_container_width=True, hide_index=True)