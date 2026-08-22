import requests
import pandas as pd
import sqlite3
import time

def fetch_master_scheme_list():
    print("Fetching data from MFAPI.in...")
    url = "https://api.mfapi.in/mf"
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        
        df = pd.DataFrame(response.json())
        print(f"Success! Retrieved {len(df)} schemes.")
        return df
    except Exception as e:
        print(f"Error fetching data: {e}")
        return None

def save_to_database(df, db_name="fund_data.db"):
    if df is None or df.empty:
        return
        
    print(f"Saving to local database: {db_name}...")
    conn = sqlite3.connect(db_name)
    df.to_sql("scheme_master", conn, if_exists="replace", index=False)
    conn.close()
    print("Data successfully committed.")

if __name__ == "__main__":
    start_time = time.time()
    schemes_df = fetch_master_scheme_list()
    save_to_database(schemes_df)
    print(f"Pipeline completed in {round(time.time() - start_time, 2)} seconds")