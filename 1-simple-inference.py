import openai

'''client = openai.OpenAI(
    base_url="http://localhost:11434/api/chat",
    api_key="")'''

import requests

# Define your prompt
prompt = "Explain the difference between AI and Machine Learning."

# Send the prompt to the local Ollama API
response = requests.post(
    "http://localhost:11434/api/generate",
    json={
        "model": "phi:latest",
        "prompt": prompt,
        "stream": False
    }
)

# Print the response
print(response.json()["response"])
