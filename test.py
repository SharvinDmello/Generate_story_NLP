import google.generativeai as genai

API_KEY = "AIzaSyD7Yent4nWQxjOQfDLYujpLM6XuB1EYWCk"

try:
    genai.configure(api_key=API_KEY)
    
    # Test with the correct model name
    model = genai.GenerativeModel('models/gemini-2.0-flash')
    response = model.generate_content("Write a short paragraph about a wizard discovering magic.")
    
    print("SUCCESS!")
    print("Response:", response.text)
    
except Exception as e:
    print(f"Error: {e}")