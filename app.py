import streamlit as st
import pandas as pd
import sqlite3

# Page configuration
st.set_page_config(page_title="Mutual Fund Analyzer", layout="wide")

def load_data():
    """Extracts the data from the local SQLite database."""
    try:
        conn = sqlite3.connect("fund_data.db")
        # Querying the table created by the ingestion script
        df = pd.read_sql("SELECT * FROM scheme_master", conn)
        conn.close()
        return df
    except Exception as e:
        st.error(f"Failed to load data. Did you run the ingestion script? Error: {e}")
        return pd.DataFrame()

# UI Layout
st.title("Mutual Fund Analyzer")
st.markdown("### Phase 1: Data Foundation & Browser")

# Load the dataset into memory
df = load_data()

if not df.empty:
    st.write(f"Total schemes available: **{len(df):,}**")
    
    # Create a layout column for the search bar
    col1, col2 = st.columns([2, 1])
    with col1:
        search_query = st.text_input("🔍 Search for a fund family or specific scheme (e.g., Nippon, Quant, HDFC):")
    
    # Filter logic
    if search_query:
        # Streamlit automatically updates when this variable changes
        filtered_df = df[df['schemeName'].str.contains(search_query, case=False, na=False)]
        st.dataframe(filtered_df, use_container_width=True, hide_index=True)
    else:
        # Display a default subset to prevent browser lag when rendering 10,000+ rows
        st.dataframe(df.head(50), use_container_width=True, hide_index=True)