import pandas as pd
import pandas_datareader.data as web
from sqlalchemy import create_engine
import requests
import io

# --- CONFIGURATION ---
# Replace with your actual database URI (e.g., 'postgresql://user:pass@localhost:5432/finance')
# We'll use SQLite for this example so you can run it immediately.
DB_ENGINE = create_engine('sqlite:///portfolio_visualizer.db')

def pull_kenneth_french():
    print("Pulling Kenneth French 3-Factor Data...")
    # 'F-F_Research_Data_Factors' contains Mkt-RF, SMB, HML, and RF
    # [0] selects the Monthly data; [1] is Annual
    df_dict = web.DataReader('F-F_Research_Data_Factors', 'famafrench', start='1900-01-01')
    df = df_dict[0] 
    
    # Cleaning: Kenneth French uses -99.99 for missing values
    df = df.replace([-99.99, -999], pd.NA)
    
    # Reset index to turn 'Date' into a column
    df.index = df.index.to_timestamp()
    df = df.reset_index()
    df.rename(columns={'index': 'date'}, inplace=True)
    
    return df

def pull_damodaran_returns():
    print("Pulling Aswath Damodaran Historical Returns...")
    url = "https://www.stern.nyu.edu/~adamodar/pc/datasets/histretSP.xls"
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    response = requests.get(url, headers=headers)
    raw_df = pd.read_excel(io.BytesIO(response.content), sheet_name='Returns by year')

    # 1. Find the header row (Dynamically)
    header_row_index = None
    for i in range(30):
        if "Year" in str(raw_df.iloc[i, 0]):
            header_row_index = i
            break
            
    df = pd.read_excel(io.BytesIO(response.content), 
                       sheet_name='Returns by year', 
                       skiprows=header_row_index + 1)

    # 2. Clean names but keep them distinct
    # We remove newlines and leading/trailing spaces
    df.columns = [str(c).replace('\n', ' ').strip() for c in df.columns]

    # 3. Handle the "Year" column and remove summary rows at the bottom
    df['Year'] = pd.to_numeric(df['Year'], errors='coerce')
    df = df.dropna(subset=['Year'])
    df['Year'] = df['Year'].astype(int)

    # 4. Filter for only the Nominal Returns section
    # Damodaran's sheet repeats names for "Real Returns". 
    # We only want the first occurrence of each asset class.
    target_map = {
        'Year': 'year',
        'S&P 500 (includes dividends)': 'sp500_return',
        '3-month T.Bill': 'risk_free_rate',
        'US T. Bond (10-year)': 'treasury_10y_return',
        'Baa Corporate Bond': 'corp_bond_return',
        'Real Estate': 'real_estate_return',
        'Gold*': 'gold_return' # Note the asterisk—this is the specific Nominal return column
    }

    # Extract only the columns we mapped
    selected_cols = []
    rename_dict = {}
    
    for original, clean in target_map.items():
        if original in df.columns:
            # We only take the FIRST instance if there are duplicates in the sheet
            col_name = original
            selected_cols.append(col_name)
            rename_dict[col_name] = clean

    df_final = df[selected_cols].rename(columns=rename_dict)

    # 5. Safety Check: De-duplicate column names just in case
    df_final = df_final.loc[:, ~df_final.columns.duplicated()]

    return df_final

def save_to_sql(df, table_name):
    print(f"Saving {len(df)} rows to SQL table: {table_name}...")
    df.to_sql(table_name, DB_ENGINE, if_exists='replace', index=False)

# --- EXECUTION ---
if __name__ == "__main__":
    try:
        # 1. Pull Kenneth French (Factors)
        ff_data = pull_kenneth_french()
        save_to_sql(ff_data, 'factors_fama_french')
        
        # 2. Pull Damodaran (Asset Classes)
        damodaran_data = pull_damodaran_returns()
        save_to_sql(damodaran_data, 'asset_class_returns_annual')
        
        print("\nSuccess! Data is now in your SQL database.")
        
    except Exception as e:
        print(f"An error occurred: {e}")