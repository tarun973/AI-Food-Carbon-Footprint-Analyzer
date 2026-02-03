import psycopg2
import pandas as pd
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# PostgreSQL connection details
DB_PARAMS = {
    "dbname": os.getenv("DB_NAME", "railway"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "your_password"),
    "host": os.getenv("DB_HOST", "autorack.proxy.rlwy.net"),
    "port": os.getenv("DB_PORT", "45049")
}

def create_table():
    """Create the food_carbon_footprint table if it doesn't exist"""
    conn = psycopg2.connect(**DB_PARAMS)
    cursor = conn.cursor()
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS food_carbon_footprint (
        id SERIAL PRIMARY KEY,
        food_item TEXT UNIQUE NOT NULL,
        carbon_footprint FLOAT NOT NULL
    );
    """)
    
    conn.commit()
    cursor.close()
    conn.close()
    print("Table created successfully!")

def store_data():
    """Load data from CSV and store in PostgreSQL"""
    # Read the CSV file
    df = pd.read_csv("carbonprint.csv")
    
    # Connect to PostgreSQL
    conn = psycopg2.connect(**DB_PARAMS)
    cursor = conn.cursor()
    
    # Insert data into the table
    for _, row in df.iterrows():
        # Use the 'name' column as food_item and 'footprint' as carbon_footprint
        cursor.execute(
            "INSERT INTO food_carbon_footprint (food_item, carbon_footprint) VALUES (%s, %s) ON CONFLICT (food_item) DO NOTHING;",
            (row["name"], row["footprint"])
        )
    
    conn.commit()
    cursor.close()
    conn.close()
    print("Data stored successfully!")

if __name__ == "__main__":
    create_table()
    store_data()
