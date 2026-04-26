import csv
import sqlite3
import os
from datetime import datetime

# Configuration
DB_PATH = 'life_os.db'
IMPORT_FOLDER = 'imports'

# Simple Keyword Categorizer
CATEGORY_KEYWORDS = {
    'Food': ['Aroma', 'Supermarket', 'Restaurant', 'Cofix', 'McDonalds'],
    'Rent': ['Rent', 'Landlord'],
    'Salary': ['Salary', 'Paycheck', 'Income'],
    'Investing': ['Stock', 'Binance', 'Exchange', 'Trade'],
    'Saving': ['Deposit', 'Savings'],
}

def get_category(description):
    desc_lower = description.lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in desc_lower:
                return category
    return 'Other'

def parse_csv(file_path):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    with open(file_path, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        # Mapping standard headers (Modify these if your bank uses different names)
        # We try to find common names for Date, Description, and Amount
        fieldnames = reader.fieldnames
        date_col = next((f for f in fieldnames if 'date' in f.lower()), None)
        desc_col = next((f for f in fieldnames if 'desc' in f.lower() or 'memo' in f.lower()), None)
        amount_col = next((f for f in fieldnames if 'amount' in f.lower() or 'value' in f.lower()), None)

        if not all([date_col, desc_col, amount_col]):
            print(f"Error: Could not find required columns in {file_path}")
            return

        count = 0
        for row in reader:
            date = row[date_col]
            description = row[desc_col]
            try:
                amount = float(row[amount_col].replace(',', ''))
            except ValueError:
                continue

            category = get_category(description)
            
            # Determine Type
            if category == 'Investing':
                trans_type = 'Investment'
            elif category == 'Saving':
                trans_type = 'Saving'
            elif amount > 0:
                trans_type = 'Income'
            else:
                trans_type = 'Expense'

            cursor.execute('''
                INSERT INTO finances (date, description, amount, category, type, account_source)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (date, description, amount, category, trans_type, os.path.basename(file_path)))
            count += 1

    conn.commit()
    conn.close()
    print(f"Successfully imported {count} transactions from {os.path.basename(file_path)}")

def scan_imports():
    if not os.path.exists(IMPORT_FOLDER):
        os.makedirs(IMPORT_FOLDER)
        
    for filename in os.listdir(IMPORT_FOLDER):
        if filename.endswith('.csv'):
            print(f"Processing {filename}...")
            parse_csv(os.path.join(IMPORT_FOLDER, filename))
            # Move to a 'processed' folder to avoid re-importing
            processed_folder = os.path.join(IMPORT_FOLDER, 'processed')
            if not os.path.exists(processed_folder):
                os.makedirs(processed_folder)
            os.rename(os.path.join(IMPORT_FOLDER, filename), os.path.join(processed_folder, filename))

if __name__ == "__main__":
    scan_imports()
