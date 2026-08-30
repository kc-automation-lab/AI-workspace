import streamlit as st
import pandas as pd
import sqlite3
import requests
import os
from dotenv import load_dotenv
from google import genai

# Load environment variables from .env file
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

# Initialize Google GenAI client securely
client = None
if api_key:
    try:
        client = genai.Client(api_key=api_key)
    except Exception as e:
        st.error(f"Failed to initialize Gemini Client: {e}")

# 1. Page Configuration
st.set_page_config(page_title="Mutual Fund Analyzer with AI", layout="wide")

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
    """Fetches historical NAV, computes return metrics, and returns the historical dataframe."""
    url = f"https://api.mfapi.in/mf/{scheme_code}"
    try:
        response = requests.get(url).json()
        if "data" not in response or not response["data"]:
            return None, None
        
        df = pd.DataFrame(response["data"])
        df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
        df["nav"] = df["nav"].astype(float)
        
        df = df.sort_values("date", ascending=True).reset_index(drop=True)
        
        latest_nav = df.iloc[-1]["nav"]
        latest_date = df.iloc[-1]["date"]
        
        def get_cagr(years):
            target_date = latest_date - pd.DateOffset(years=years)
            past_df = df[df["date"] <= target_date]
            if past_df.empty:
                return "N/A"
            past_nav = past_df.iloc[-1]["nav"]
            cagr = ((latest_nav / past_nav) ** (1 / years) - 1) * 100
            return round(cagr, 2)

        metrics = {
            "Latest NAV": f"₹{latest_nav:.2f}",
            "1-Year Return": f"{get_cagr(1)}%",
            "3-Year CAGR": f"{get_cagr(3)}%"
        }
        
        return metrics, df
    except Exception:
        return None, None

# 3. App Header
st.title("Mutual Fund Analyzer & AI Assistant")
st.markdown("### Phase 3: Engine + Generative AI Integration")

# 4. Load Data
df = load_data()

if not df.empty:
    st.write(f"Total schemes available: **{len(df):,}**")
    
    search_query = st.text_input("🔍 Search for a fund family or scheme (e.g., Nippon, Parag Parikh, HDFC):")
    
    if search_query:
        filtered_df = df[df["schemeName"].str.contains(search_query, case=False, na=False)]
        
        if not filtered_df.empty:
            selected_fund = st.selectbox("Select a fund to analyze:", filtered_df["schemeName"])
            
            if st.button("Calculate Performance"):
                scheme_code = filtered_df[filtered_df["schemeName"] == selected_fund]["schemeCode"].values[0]
                
                with st.spinner("Calculating historical metrics and generating chart..."):
                    metrics, nav_history_df = calculate_fund_metrics(scheme_code)
                    
                    if metrics and nav_history_df is not None:
                        st.markdown(f"#### Results for: {selected_fund}")
                        
                        col1, col2, col3 = st.columns(3)
                        col1.metric("Latest NAV", metrics["Latest NAV"])
                        col2.metric("1-Year Return", metrics["1-Year Return"])
                        col3.metric("3-Year CAGR", metrics["3-Year CAGR"])
                        
                        st.markdown("#### Historical NAV Trend")
                        st.line_chart(nav_history_df.set_index("date")["nav"])
                        
                        # Store selected fund in session state for the AI assistant
                        st.session_state["active_fund"] = selected_fund
                    else:
                        st.error("Historical data could not be retrieved for this fund.")
        else:
            st.warning("No schemes match your search criteria.")
    else:
        st.dataframe(df.head(50), use_container_width=True, hide_index=True)

    # --- AI JARGON EXPLAINER & ASSISTANT MODULE ---
    st.markdown("---")
    st.markdown("### 🤖 Fund AI Assistant & Jargon Explainer")
    st.markdown("Ask questions about financial terms, investment concepts, or background details on your selected fund.")

    if client is None:
        st.warning("Gemini API key not detected or invalid. Please check your `.env` file configuration.")
    else:
        user_question = st.text_input("Ask a question (e.g., 'What is a Sharpe ratio?' or 'Who manages this fund?'):")
        
        if st.button("Ask AI"):
            if user_question:
                current_fund = st.session_state.get("active_fund", "No specific fund selected")
                system_prompt = (
                    "You are an objective financial education assistant. "
                    "Explain terms in plain, clear language. If asked about a fund manager or details, "
                    "provide public knowledge accurately. Never give specific buy/sell financial advice; "
                    "always frame information as educational and mathematical calculation."
                )
                prompt_payload = f"Context: The user is currently looking at {{current_fund}}. Question: {{user_question}}"
                
                with st.spinner("Thinking..."):
                    try:
                        response = client.models.generate_content(
                            model='gemini-2.5-flash',
                            contents=prompt_payload,
                        )
                        st.markdown("**AI Response:**")
                        st.write(response.text)
                    except Exception as e:
                        st.error(f"Error generating AI response: {e}")
            else:
                st.warning("Please enter a question first.")