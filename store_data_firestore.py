import pandas as pd
import os
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv
import json

# Load environment variables from .env file
load_dotenv()

def initialize_firebase():
    """Initialize Firebase Admin SDK"""
    try:
        # Check if Firebase is already initialized
        if not firebase_admin._apps:
            # Check if running locally with service account key file
            if os.path.exists("hacks-75bfb-firebase-adminsdk-fbsvc-b79916f50b.json"):
                cred = credentials.Certificate("hacks-75bfb-firebase-adminsdk-fbsvc-b79916f50b.json")
                firebase_admin.initialize_app(cred)
            else:
                # For deployment, use config file
                config_file = "config.json"
                if os.path.exists(config_file):
                    with open(config_file, "r") as f:
                        config = json.load(f)
                    
                    firebase_config = config.get("firebase", {}).get("service_account", {})
                    if firebase_config:
                        cred = credentials.Certificate(firebase_config)
                        firebase_admin.initialize_app(cred)
                    else:
                        raise ValueError("Firebase service account not configured in config.json")
                else:
                    raise ValueError("config.json file not found")
        
        # Get Firestore client
        db = firestore.client()
        return db
    except Exception as e:
        print(f"Error initializing Firebase: {e}")
        return None

def create_collection():
    """Create the food_carbon_footprint collection if it doesn't exist"""
    db = initialize_firebase()
    if not db:
        print("Failed to initialize Firebase")
        return False
    
    # Check if collection exists by trying to get a document
    food_ref = db.collection('food_carbon_footprint').limit(1).get()
    
    if len(food_ref) == 0:
        print("Collection 'food_carbon_footprint' will be created when data is added")
    else:
        print("Collection 'food_carbon_footprint' already exists")
    
    return True

def store_data():
    """Load data from CSV and store in Firestore"""
    db = initialize_firebase()
    if not db:
        print("Failed to initialize Firebase")
        return False
    
    # Read the CSV file
    df = pd.read_csv("carbonprint.csv")
    
    # Create a batch to perform multiple writes
    batch = db.batch()
    batch_size = 0
    batch_limit = 500  # Firestore has a limit of 500 operations per batch
    
    # Counter for tracking progress
    total_rows = len(df)
    processed_rows = 0
    
    # Get a reference to the collection
    collection_ref = db.collection('food_carbon_footprint')
    
    # Insert data into Firestore
    for _, row in df.iterrows():
        # Use the 'name' column as document ID (with special characters removed)
        doc_id = row["name"].replace("/", "_").replace(".", "_")
        
        # Create document data
        doc_data = {
            "food_item": row["name"],
            "carbon_footprint": float(row["footprint"]),
            "group": row["group"] if "group" in row else "",
            "category": row["category"] if "category" in row else ""
        }
        
        # Add document to batch
        doc_ref = collection_ref.document(doc_id)
        batch.set(doc_ref, doc_data)
        batch_size += 1
        
        # If batch is full, commit it and start a new one
        if batch_size >= batch_limit:
            batch.commit()
            print(f"Batch committed: {batch_size} documents")
            batch = db.batch()
            batch_size = 0
        
        # Update progress
        processed_rows += 1
        if processed_rows % 50 == 0:
            print(f"Progress: {processed_rows}/{total_rows} rows processed")
    
    # Commit any remaining documents
    if batch_size > 0:
        batch.commit()
        print(f"Final batch committed: {batch_size} documents")
    
    print(f"Data stored successfully! Total documents: {processed_rows}")
    return True

if __name__ == "__main__":
    print("Initializing Firebase...")
    create_collection()
    print("Storing data in Firestore...")
    store_data()
