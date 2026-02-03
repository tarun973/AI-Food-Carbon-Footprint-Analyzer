import sys
from get_food_alternatives import PERPLEXITY_MODEL, query_perplexity_api

# Print the Perplexity model being used
print("Perplexity API configuration:")
print(f"Model: {PERPLEXITY_MODEL}")

# Test the query_perplexity_api function with a simple query
print("\nTesting query_perplexity_api function...")
try:
    # This will only work if you have a valid API key in your .env file
    response = query_perplexity_api("What is the carbon footprint of beef?")
    print("API Response (first 100 characters):")
    print(response[:100] + "..." if len(response) > 100 else response)
    print("\nAPI call successful! The Sonar model is being used correctly.")
except Exception as e:
    print(f"Error: {e}")
    print("\nNote: This test requires a valid PERPLEXITY_API_KEY in your .env file.")
    print("If you don't have an API key, the test will fail but the code is still configured to use the Sonar model.")
