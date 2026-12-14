import io
import os
import time
import pandas as pd
import requests

# Downloads CFPB complaints for the 4 biggest US banks, one bank and one year at a time.
# Each part is saved in raw_parts/ so the script can be stopped and run again safely.

url = "https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/"

banks = [
    'JPMORGAN CHASE & CO.',
    'BANK OF AMERICA, NATIONAL ASSOCIATION',
    'WELLS FARGO & COMPANY',
    'CITIBANK, N.A.',
]
years = [2022, 2023, 2024, 2025, 2026]

headers = {'User-Agent': 'Mozilla/5.0'}

os.makedirs('raw_parts', exist_ok=True)


def get_complaints(bank, start, end):
    """Download complaints for one bank from start to end (both dates included).
    Retries if the server says 'too many requests' (429)."""
    params = {
        'company': bank,
        'date_received_min': start,
        'date_received_max': end,
        'format': 'csv',
    }
    wait = 30
    for attempt in range(6):
        response = requests.get(url, params=params, headers=headers, timeout=180)
        if response.status_code == 429:
            print(f'  Too many requests, waiting {wait} seconds...')
            time.sleep(wait)
            wait = wait * 2
            continue
        response.raise_for_status()
        return pd.read_csv(io.StringIO(response.text), dtype=str)
    raise Exception('Still blocked after 6 tries, run the script again later.')


for bank in banks:
    for year in years:
        short_name = bank.split(',')[0].replace(' ', '_').replace('&', 'AND').replace('.', '')
        file_path = f'raw_parts/{short_name}_{year}.parquet'

        if os.path.exists(file_path):
            print(bank, year, 'already downloaded, skipping')
            continue

        # The API includes the end date, so each year ends on Dec 31.
        # (Ending on Jan 1 of the next year downloaded Jan 1 twice.)
        start = f'{year}-01-01'
        end = f'{year}-12-31'
        df_part = get_complaints(bank, start, end)

        if len(df_part) >= 100000:
            first_half = get_complaints(bank, start, f'{year}-06-30')
            time.sleep(10)
            second_half = get_complaints(bank, f'{year}-07-01', end)
            df_part = pd.concat([first_half, second_half])

        df_part.to_parquet(file_path, index=False)
        print(bank, year, len(df_part))
        time.sleep(10)   # slow down between requests


files = [os.path.join('raw_parts', f) for f in os.listdir('raw_parts') if f.endswith('.parquet')]
df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
df.to_parquet('complaints_4banks_2022_2026.parquet', index=False)

print('Total rows:', len(df))
print(df['Date received'].min(), df['Date received'].max())
