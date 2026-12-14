import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)

# Database login comes from the .env file, never from the code.
load_dotenv()


# ----------------------------------------
# 1. Load data
# ----------------------------------------
df = pd.read_parquet('complaints_4banks_2022_2026.parquet')
print(df.shape)  # about 344,886 rows and 15 columns


# ----------------------------------------
# 2. Clean column names
# ----------------------------------------
df.columns = df.columns.str.replace({' ': '_', '-': '_'}).str.lower()
df = df.rename(columns={'timely_response?': 'timely_response'})


# ----------------------------------------
# 3. Check null values
# ----------------------------------------
print(df.isna().sum())
# sub_issue ~30,676 nulls, company_public_response ~102,472, state 3,190, zip_code 828,
# company_response_to_consumer 1


# ----------------------------------------
# 4. Drop columns not needed
# ----------------------------------------
# company_public_response is empty for about 30% of rows (banks can choose not to write one).
df = df.drop(columns=['tags', 'company_public_response', 'state', 'zip_code'])


# ----------------------------------------
# 5. Remove duplicates
# ----------------------------------------
# 407 duplicates, all dated Jan 1: the old download overlapped one day between years.
print(df.duplicated().sum())
df = df.drop_duplicates(subset='complaint_id')
assert df['complaint_id'].is_unique


# ----------------------------------------
# 6. Drop the one row with no company response
# ----------------------------------------
df = df.dropna(subset='company_response_to_consumer')


# ----------------------------------------
# 7. Fix data types
# ----------------------------------------
# The API gives a UTC timestamp like '2022-01-01T00:00:39.000Z'.
# Keep only the date part. Converting the full timestamp to Eastern time moved
# 15% of complaints to the previous day (and created a fake 2021).
df['date_received'] = pd.to_datetime(df['date_received'].str[:10], format='%Y-%m-%d', errors='raise')
print(df['date_received'].min(), df['date_received'].max())
assert df['date_received'].min() >= pd.Timestamp('2022-01-01')

df['timely_response'] = df['timely_response'].replace({'Yes': 'True', 'No': 'False'})


# ----------------------------------------
# 8. Add year and month columns
# ----------------------------------------
df['year'] = df['date_received'].dt.year
df['month'] = df['date_received'].dt.month


# ----------------------------------------
# 9. Fix product names (CFPB renamed some products over time)
# ----------------------------------------
product_map = {
    'Credit card or prepaid card': 'Credit / prepaid card',
    'Credit card': 'Credit / prepaid card',
    'Prepaid card': 'Credit / prepaid card',

    'Credit reporting, credit repair services, or other personal consumer reports': 'Credit reporting',
    'Credit reporting or other personal consumer reports': 'Credit reporting',
    'Debt or credit management': 'Credit reporting',

    'Payday loan, title loan, or personal loan': 'Payday / personal loan',
    'Payday loan, title loan, personal loan, or advance loan': 'Payday / personal loan',
}
df['product_group'] = df['product'].replace(product_map)
print(pd.crosstab(df['product_group'], df['year']))


# ----------------------------------------
# 10. Load into PostgreSQL
# ----------------------------------------
engine = create_engine(
    f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '5432')}/{os.getenv('DB_NAME')}"
)
df.to_sql(name='bank_complain', con=engine, if_exists='replace', index=False)
print('Loaded', len(df), 'rows into bank_complain')
