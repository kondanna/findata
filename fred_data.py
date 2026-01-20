import pandas as pd
import pandas_datareader.data as web
from sqlalchemy import create_engine
import datetime

# --- CONFIG ---
DB_ENGINE = create_engine('sqlite:///portfolio_visualizer.db')
START_DATE = '1950-01-01'
END_DATE = datetime.datetime.now()

def pull_fred_data():
    print("Pulling Inflation and Risk-Free rates from FRED...")
    
    # Define the series we want
    # CPIAUCSL = Inflation Index, TB3MS = 3-Month T-Bill (Monthly %)
    series_ids = ['CPIAUCSL', 'TB3MS']
    
    # Pull data
    df = web.DataReader(series_ids, 'fred', START_DATE, END_DATE)
    
    # 1. Calculate Monthly Inflation Rate
    # CPI is an index (e.g., 250.1). We need the % change from the previous month.
    df['monthly_inflation'] = df['CPIAUCSL'].pct_change()
    
    # 2. Convert T-Bill to Monthly Decimal
    # FRED gives TB3MS as an annualized percentage (e.g., 4.5 means 4.5%).
    # We convert it to a monthly decimal for easier math ( (4.5 / 100) / 12 )
    df['risk_free_rate_monthly'] = (df['TB3MS'] / 100) / 12
    
    df = df.reset_index()
    df.rename(columns={'DATE': 'date'}, inplace=True)
    
    return df

# --- EXECUTION ---
if __name__ == "__main__":
    fred_df = pull_fred_data()
    
    # Save to SQL
    fred_df.to_sql('macro_indicators', DB_ENGINE, if_exists='replace', index=False)
    print("FRED data saved to 'macro_indicators' table.")