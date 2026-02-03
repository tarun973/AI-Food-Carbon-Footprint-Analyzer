import os
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv
import json
import requests

# Load environment variables from .env file
load_dotenv()

# Perplexity API details
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
if PERPLEXITY_API_KEY and PERPLEXITY_API_KEY.startswith('"') and PERPLEXITY_API_KEY.endswith('"'):
    # Remove quotes if they exist
    PERPLEXITY_API_KEY = PERPLEXITY_API_KEY[1:-1]
# Perplexity API model to use
PERPLEXITY_MODEL = "sonar"  # Using the Sonar model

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

def get_food_footprint(food_item):
    """
    Query the Firestore database to get the carbon footprint of a food item
    
    Args:
        food_item (str): The name of the food item
        
    Returns:
        float or None: The carbon footprint value if found, None otherwise
    """
    try:
        db = initialize_firebase()
        if not db:
            print("Failed to initialize Firebase")
            return None
        
        # Query Firestore for the food item
        # First try exact match
        food_ref = db.collection('food_carbon_footprint').where('food_item', '==', food_item).limit(1).get()
        
        # If no exact match, try case-insensitive contains match
        if len(food_ref) == 0:
            # Firestore doesn't support LIKE queries directly, so we need to get all documents
            # and filter them in Python
            all_foods = db.collection('food_carbon_footprint').get()
            
            # Filter for items containing the search term (case-insensitive)
            matches = [doc for doc in all_foods if food_item.lower() in doc.get('food_item', '').lower()]
            
            # If we found matches, use the first one
            if matches:
                return matches[0].get('carbon_footprint')
            else:
                return None
        else:
            # Return the carbon footprint from the exact match
            return food_ref[0].get('carbon_footprint')
    except Exception as e:
        print(f"Error querying database: {e}")
        return None

def query_perplexity_api(query):
    """
    Send a query to the Perplexity API using direct API calls
    
    Args:
        query (str): The query to send to the API
        
    Returns:
        str: The response from the API
    """
    if not PERPLEXITY_API_KEY:
        print("Error: PERPLEXITY_API_KEY not found in environment variables.")
        return "Error: API key not found. Please check your environment variables."
    
    try:
        # Set up headers with API key
        headers = {"Authorization": f"Bearer {PERPLEXITY_API_KEY}"}
        
        print(f"Using Perplexity API Key: {PERPLEXITY_API_KEY[:5]}...")
        
        # Try the v1 endpoint first
        try:
            print("Trying v1 API endpoint...")
            response = requests.post(
                "https://api.perplexity.ai/v1/query",
                json={"query": query},
                headers=headers
            )
            response.raise_for_status()
            
            # Extract and return the response text
            result = response.json().get("response", "No answer found.")
            print("Successfully used v1 endpoint")
            return result
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                print("v1 endpoint not found, trying chat completions endpoint...")
                
                # Try multiple models in sequence
                models_to_try = ["sonar", "sonar-pro", "llama-3-sonar-small-32k"]
                
                for model in models_to_try:
                    try:
                        print(f"Trying model: {model}")
                        response = requests.post(
                            "https://api.perplexity.ai/chat/completions",
                            json={
                                "model": model,
                                "messages": [{"role": "user", "content": query}]
                            },
                            headers=headers
                        )
                        response.raise_for_status()

                        # Extract and return the response text
                        result = response.json().get("choices", [{}])[0].get("message", {}).get("content", "No answer found.")
                        print(f"Successfully used chat completions endpoint with model {model}")
                        return result
                    except Exception as model_error:
                        print(f"Error with model {model}: {model_error}")
                        # If this is the last model to try, re-raise the exception
                        if model == models_to_try[-1]:
                            raise model_error
                        # Otherwise, continue to the next model
                        continue
            else:
                raise e
    
    except requests.exceptions.HTTPError as e:
        print(f"HTTP Error: {e}")
        if hasattr(e, 'response') and e.response.status_code == 401:
            return "Authentication failed. Please check your API key."
        return f"HTTP Error: {str(e)}"
    
    except requests.exceptions.ConnectionError:
        print("Connection Error: Failed to connect to the Perplexity API.")
        return "Connection Error: Failed to connect to the Perplexity API. Please check your internet connection."
    
    except requests.exceptions.Timeout:
        print("Timeout Error: The request to the Perplexity API timed out.")
        return "Timeout Error: The request to the Perplexity API timed out."
    
    except Exception as e:
        print(f"Error querying Perplexity API: {e}")
        return f"Error connecting to Perplexity API: {str(e)}. Please try again later."

def get_food_alternative(food_item):
    """
    Get eco-friendly alternatives for a food item
    
    Args:
        food_item (str): The name of the food item
        
    Returns:
        str: The suggested alternatives or an error message
    """
    footprint = get_food_footprint(food_item)
    if footprint is None:
        return f"Food item '{food_item}' not found in the database."
    
    query = f"Suggest eco-friendly alternatives to {food_item}, which has a carbon footprint of {footprint} kg CO2e. Please provide 3-5 alternatives with lower carbon footprints, explaining why they are more environmentally friendly. Include approximate carbon footprint values for each alternative if possible."
    return query_perplexity_api(query)

def analyze_ocr_text_with_perplexity(ocr_text, prompt=None):
    """
    Analyze OCR text using Perplexity API
    
    Args:
        ocr_text (str): Text extracted from image using OCR
        prompt (str, optional): Additional prompt to guide the analysis
        
    Returns:
        str: The analysis result from Perplexity API
    """
    if not PERPLEXITY_API_KEY:
        print("Error: PERPLEXITY_API_KEY not found in environment variables.")
        return "Error: API key not found. Please check your environment variables."
    
    try:
        # Default prompt if none provided
        if prompt is None:
            prompt = "Identify the food items in this text and suggest eco-friendly alternatives with lower carbon footprints."
        
        # Create the full prompt with OCR text
        full_prompt = f"{prompt}\n\nOCR Text from Image:\n{ocr_text}"
        print(f"Sending OCR text to Perplexity: {ocr_text[:100]}...")
        
        # Use the query_perplexity_api function to send the request
        return query_perplexity_api(full_prompt)
    
    except Exception as e:
        print(f"Error analyzing OCR text with Perplexity API: {e}")
        return f"Error connecting to Perplexity API: {str(e)}. Please try again later."

def chat_with_perplexity(message, chat_history=None):
    """
    Chat with Perplexity API
    
    Args:
        message (str): User's message
        chat_history (list, optional): List of previous messages in the conversation
        
    Returns:
        str: The response from Perplexity API
    """
    # Add instruction to generate original response without pasting similar items from dataset
    message = f"{message}\n\nPlease provide an original response without pasting similar items from your training dataset. Focus on generating a helpful, concise answer."
    if not PERPLEXITY_API_KEY:
        print("Error: PERPLEXITY_API_KEY not found in environment variables.")
        return "Error: API key not found. Please check your environment variables."
    
    try:
        # Format the chat history for the API
        formatted_messages = []
        if chat_history:
            for msg in chat_history:
                role = "user" if msg.get("role") == "user" else "assistant"
                formatted_messages.append({"role": role, "content": msg.get("content", "")})
        
        # Add the current message
        formatted_messages.append({"role": "user", "content": message})
        
        # Set up headers with API key
        headers = {"Authorization": f"Bearer {PERPLEXITY_API_KEY}"}
        
        print(f"Using Perplexity API Key: {PERPLEXITY_API_KEY[:5]}...")
        
        # Try multiple models in sequence
        models_to_try = ["sonar", "sonar-pro", "llama-3-sonar-small-32k"]
        
        for model in models_to_try:
            try:
                print(f"Trying model: {model}")
                response = requests.post(
                    "https://api.perplexity.ai/chat/completions",
                    json={
                        "model": model,
                        "messages": formatted_messages
                    },
                    headers=headers
                )
                
                # Print response status for debugging
                print(f"Perplexity API response status: {response.status_code}")
                
                # If there's an error, print the response content
                if response.status_code != 200:
                    print(f"Perplexity API error response: {response.text}")
                
                response.raise_for_status()
                
                # Extract and return the response text
                result = response.json().get("choices", [{}])[0].get("message", {}).get("content", "No response found.")
                print(f"Successfully used chat completions endpoint with model {model}")
                return result
            except Exception as model_error:
                print(f"Error with model {model}: {model_error}")
                # If this is the last model to try, re-raise the exception
                if model == models_to_try[-1]:
                    raise model_error
                # Otherwise, continue to the next model
                continue
    
    except requests.exceptions.HTTPError as e:
        print(f"HTTP Error: {e}")
        if hasattr(e, 'response') and e.response.status_code == 401:
            return "Authentication failed. Please check your API key."
        return f"HTTP Error: {str(e)}"
    
    except requests.exceptions.ConnectionError:
        print("Connection Error: Failed to connect to the Perplexity API.")
        return "Connection Error: Failed to connect to the Perplexity API. Please check your internet connection."
    
    except requests.exceptions.Timeout:
        print("Timeout Error: The request to the Perplexity API timed out.")
        return "Timeout Error: The request to the Perplexity API timed out."
    
    except Exception as e:
        print(f"Error chatting with Perplexity API: {e}")
        return f"Error connecting to Perplexity API: {str(e)}. Please try again later."

def get_itemized_bill_analysis(food_items):
    """
    Analyze a list of food items and provide a comprehensive analysis of their carbon footprint
    and suggest alternatives
    
    Args:
        food_items (list): List of food item names
        
    Returns:
        str: The analysis result
    """
    if not food_items:
        return "No food items provided for analysis."
    
    # Get carbon footprint for each item
    footprints = []
    valid_items = []
    
    for item in food_items:
        footprint = get_food_footprint(item)
        if footprint is not None:
            footprints.append(footprint)
            valid_items.append(item)
    
    if not valid_items:
        return "None of the provided food items were found in our database."
    
    # Calculate total footprint
    total_footprint = sum(footprints)
    
    # Create a summary of the items and their footprints
    items_summary = "\n".join([f"- {item}: {footprint} kg CO2e" for item, footprint in zip(valid_items, footprints)])
    
    # Create the prompt for Perplexity API
    prompt = f"""
    I have an itemized bill with the following food items and their carbon footprints:
    
    {items_summary}
    
    Total carbon footprint: {total_footprint:.2f} kg CO2e
    
    Please analyze this list and provide:
    1. An assessment of the overall environmental impact
    2. Suggestions for eco-friendly alternatives for the highest-impact items
    3. Tips for reducing the carbon footprint of my food choices in general
    
    Include approximate carbon footprint values for the alternatives if possible.
    """
    
    # Get analysis from Perplexity API
    analysis = query_perplexity_api(prompt)
    
    return analysis

if __name__ == "__main__":
    # Example usage
    food_item = input("Enter a food item to get eco-friendly alternatives: ")
    response = get_food_alternative(food_item)
    print(f"\nEco-friendly alternatives for {food_item}:\n{response}")
