import os
import psycopg2
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# PostgreSQL connection details from environment variables
DB_PARAMS = {
    "dbname": os.getenv("DB_NAME", "railway"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "your_password"),
    "host": os.getenv("DB_HOST", "autorack.proxy.rlwy.net"),
    "port": os.getenv("DB_PORT", "45049")
}

def test_db_connection():
    """
    Test the connection to the PostgreSQL database
    
    Returns:
        bool: True if the connection is successful, False otherwise
    """
    try:
        print("Attempting to connect to PostgreSQL database with the following parameters:")
        print(f"  Host: {DB_PARAMS['host']}")
        print(f"  Port: {DB_PARAMS['port']}")
        print(f"  Database: {DB_PARAMS['dbname']}")
        print(f"  User: {DB_PARAMS['user']}")
        print(f"  Password: {'*' * len(DB_PARAMS['password'])}")
        
        # Try to connect to the database
        conn = psycopg2.connect(**DB_PARAMS)
        
        # Get server version
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        db_version = cursor.fetchone()
        
        print("\nDatabase connection successful!")
        print(f"PostgreSQL server version: {db_version[0]}")
        
        # Check if the food_carbon_footprint table exists
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'food_carbon_footprint'
            );
        """)
        table_exists = cursor.fetchone()[0]
        
        if table_exists:
            print("The 'food_carbon_footprint' table exists.")
            
            # Count the number of rows in the table
            cursor.execute("SELECT COUNT(*) FROM food_carbon_footprint;")
            row_count = cursor.fetchone()[0]
            print(f"The table contains {row_count} rows.")
            
            # Get a sample of the data
            if row_count > 0:
                cursor.execute("SELECT food_item, carbon_footprint FROM food_carbon_footprint LIMIT 5;")
                sample_data = cursor.fetchall()
                print("\nSample data from the table:")
                for item, footprint in sample_data:
                    print(f"  {item}: {footprint} kg CO2e")
        else:
            print("The 'food_carbon_footprint' table does not exist.")
            print("You need to run 'store_data_pg.py' to create the table and load data.")
        
        # Close the connection
        cursor.close()
        conn.close()
        
        return True
    
    except psycopg2.OperationalError as e:
        print(f"\nError: Could not connect to the PostgreSQL database.")
        print(f"Details: {e}")
        print("\nPossible solutions:")
        print("1. Check if your database credentials are correct in the .env file")
        print("2. Make sure the database server is running and accessible")
        print("3. Check if your IP is allowed to connect to the database (firewall settings)")
        return False
    
    except Exception as e:
        print(f"\nError: {e}")
        return False

if __name__ == "__main__":
    print("Testing connection to PostgreSQL database...")
    success = test_db_connection()
    
    if success:
        print("\nSuccess! Your PostgreSQL database connection is working correctly.")
    else:
        print("\nFailed to connect to the PostgreSQL database. Please check the errors above.")
