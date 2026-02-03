import os
import requests
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Get Perplexity API key from environment variables
API_KEY = os.getenv("PERPLEXITY_API_KEY")

def test_perplexity_api():
    """
    Test the connection to the Perplexity API
    
    Returns:
        bool: True if the connection is successful, False otherwise
    """
    if not API_KEY:
        print("Error: PERPLEXITY_API_KEY not found in environment variables.")
        print("Please make sure you have created a .env file with your API key.")
        return False
    
    try:
        # Simple test query
        query = "What are some eco-friendly food options?"
        
        headers = {"Authorization": f"Bearer {API_KEY}"}
        
        # Try the v1 endpoint first
        try:
            print("Trying v1 API endpoint...")
            response = requests.post(
                "https://api.perplexity.ai/v1/query",
                json={"query": query},
                headers=headers
            )
            response.raise_for_status()
            
            # Print the response
            result = response.json().get("response", "No answer found.")
            print("\nAPI Test Successful! Response from v1 endpoint:")
            print("-" * 50)
            print(result[:500] + "..." if len(result) > 500 else result)
            print("-" * 50)
            
            return True
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                print("v1 endpoint not found, trying chat completions endpoint...")
                
                # Try multiple models in sequence
                models_to_try = ["sonar", "sonar-pro", "llama-3-sonar-small-32k"]
                
                for model in models_to_try:
                    try:
                        print(f"\nTrying model: {model}")
                        response = requests.post(
                            "https://api.perplexity.ai/chat/completions",
                            json={
                                "model": model,
                                "messages": [{"role": "user", "content": query}]
                            },
                            headers=headers
                        )
                        response.raise_for_status()

                        # Print the response
                        result = response.json().get("choices", [{}])[0].get("message", {}).get("content", "No answer found.")
                        print(f"\nAPI Test Successful with model {model}! Response from chat completions endpoint:")
                        print("-" * 50)
                        print(result[:500] + "..." if len(result) > 500 else result)
                        print("-" * 50)

                        return True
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
        if response.status_code == 401:
            print("Authentication failed. Please check your API key.")
        return False
    
    except requests.exceptions.ConnectionError:
        print("Connection Error: Failed to connect to the Perplexity API.")
        print("Please check your internet connection.")
        return False
    
    except requests.exceptions.Timeout:
        print("Timeout Error: The request to the Perplexity API timed out.")
        return False
    
    except requests.exceptions.RequestException as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    print("Testing connection to Perplexity API...")
    success = test_perplexity_api()
    
    if success:
        print("\nSuccess! Your Perplexity API key is working correctly.")
    else:
        print("\nFailed to connect to the Perplexity API. Please check the errors above.")
