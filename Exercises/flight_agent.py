import gradio as gr
import re
import os
from dotenv import load_dotenv # Import load_dotenv from dotenv

# --- Configuration (for actual Gemini API, if you integrate it) ---
# Load environment variables from a .env file
load_dotenv()

# Get your API key from environment variables
# Note: For this to work in a local environment, you need to set GOOGLE_API_KEY
# in a .env file in the same directory as this script.
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY") 

# This block enables the Gemini API for general conversation
if GOOGLE_API_KEY:
    import google.generativeai as genai
    genai.configure(api_key=GOOGLE_API_KEY)
    print("Gemini API configured successfully.")
else:
    print("GOOGLE_API_KEY not found in environment variables. Gemini API integration will be skipped.")

# --- External Tool Simulation (Google Flights) ---
# In a real tool environment, this would be handled by the system.
# For local testing, we simulate the `google_flights.search` output structure.
class Flight:
    def __init__(self, origin, destination, airline, price, stops, duration, layover=None, flight_url=None):
        self.origin = origin
        self.destination = destination
        self.airline = airline
        self.price = price
        self.stops = stops
        self.duration = duration
        self.layover = layover # Example: "5 hr 30 min in Istanbul (SAW)"
        self.flight_url = flight_url # URL to view flight details

class SearchResult:
    def __init__(self, flights=None, flights_shopping_url=None):
        self.flights = flights if flights is not None else []
        self.flights_shopping_url = flights_shopping_url

# This function simulates the output of the google_flights.search tool
# In a real deployed agent, this would be an actual tool call provided by the environment.
def google_flights_search_tool(origin, destination, earliest_departure_date, latest_departure_date, one_way):
    """
    Simulates calling the google_flights.search tool.
    In a live agent environment, this function would be provided by the platform.
    """
    print(f"Simulating google_flights.search for: {origin} to {destination} on {earliest_departure_date}")
    
    # Normalize inputs for dummy data comparison
    origin_lower = origin.lower()
    destination_lower = destination.lower()
    
    # Dummy data based on previous search results
    if (origin_lower == "beirut" or origin_lower == "lebanon") and destination_lower == "paris" and earliest_departure_date == "2025-08-15":
        return SearchResult(
            flights=[
                Flight("BEY", "ORY", "Transavia", "$615", 0, "5 hr 0 min", flight_url="https://www.google.com/travel/flights?q=..."),
                Flight("BEY", "CDG", "MEA", "$881", 0, "4 hr 40 min", flight_url="https://www.google.com/travel/flights?q=..."),
                Flight("BEY", "CDG", "Air France", "$956", 0, "4 hr 40 min", flight_url="https://www.google.com/travel/flights?q=..."),
                Flight("BEY", "ORY", "Pegasus", "$591", 1, "11 hr 10 min", layover="5 hr 30 min in Istanbul (SAW)", flight_url="https://www.google.com/travel/flights?q=..."),
                Flight("BEY", "CDG", "SunExpress", "$667", 1, "7 hr 35 min", layover="1 hr 55 min in Antalya (AYT)", flight_url="https://www.google.com/travel/flights?q=...")
            ],
            flights_shopping_url="https://www.google.com/travel/flights?tfs=..."
        )
    elif origin_lower == "new york" and destination_lower == "london" and earliest_departure_date == "2025-09-10":
        return SearchResult(
            flights=[
                Flight("JFK", "LHR", "British Airways", "$750", 0, "7 hr 0 min", flight_url="https://www.google.com/travel/flights?q=..."),
                Flight("JFK", "LHR", "Virgin Atlantic", "$780", 0, "6 hr 50 min", flight_url="https://www.google.com/travel/flights?q=..."),
                Flight("EWR", "LHR", "United Airlines", "$720", 0, "7 hr 10 min", flight_url="https://www.google.com/travel/flights?q=...")
            ],
            flights_shopping_url="https://www.google.com/travel/flights?tfs=..."
        )
    return SearchResult() # Return empty SearchResult if no dummy data matches

# --- Chatbot Logic ---
# This function defines how your chatbot responds to messages.
def chatbot_response(message, history):
    # 1. Attempt to parse flight details from the user's message
    # This regex now looks for phrases like "flight from [origin] to [destination] on [YYYY-MM-DD]"
    # or "flight from [origin] to [destination] on [DD/MM/YYYY]" or "DD-MM-YYYY"
    flight_pattern = r"flight from (.*?) to (.*?) on ((\d{4}-\d{2}-\d{2})|(\d{2}[-/]\d{2}[-/]\d{4}))"
    match = re.search(flight_pattern, message, re.IGNORECASE)

    if match:
        origin = match.group(1).strip()
        destination = match.group(2).strip()
        raw_date = match.group(3).strip()

        # Normalize the date to YYYY-MM-DD format for internal use
        if re.match(r"\d{2}[-/]\d{2}[-/]\d{4}", raw_date):
            day, month, year = re.split(r'[-/]', raw_date)
            date = f"{year}-{month}-{day}"
        else:
            date = raw_date # Already in YYYY-MM-DD format

        try:
            # 2. Call the flight search tool
            # Replace google_flights_search_tool with google_flights.search in a live environment
            results = google_flights_search_tool(
                origin=origin,
                destination=destination,
                earliest_departure_date=date,
                latest_departure_date=date,
                one_way=True
            )

            # 3. Format the tool's response into a human-readable message for the user
            if results.flights:
                response_text = f"Great! Here are some flight options from {origin.title()} to {destination.title()} on {date}:\n\n"
                for flight in results.flights:
                    layover_info = f" (Layover: {flight.layover})" if flight.layover else ""
                    response_text += (
                        f"- ✈️ **Airline:** {flight.airline}, "
                        f"**Price:** {flight.price}, "
                        f"**Stops:** {flight.stops}, "
                        f"**Duration:** {flight.duration}"
                        f"{layover_info}"
                        f" [More Info]({flight.flight_url})\n" if flight.flight_url else "\n"
                    )
                if results.flights_shopping_url:
                    response_text += f"\nFor more options, you can visit: [Google Flights]({results.flights_shopping_url})"
                return response_text
            else:
                return (
                    f"I couldn't find any flights from {origin.title()} to {destination.title()} on {date}. "
                    "Perhaps try a different date or check for nearby airports? 🤔"
                )
        except Exception as e:
            print(f"Error calling flight search tool: {e}")
            return "I'm sorry, I encountered an error while searching for flights. Please try again later."
    else:
        # 4. If no flight request is detected, use the Gemini API for general conversation.
        if GOOGLE_API_KEY:
            model = genai.GenerativeModel('gemini-2.5-flash-preview-05-20')
            try:
                # Append history for contextual conversation if needed (simple example here)
                chat_history = []
                for user_msg, bot_msg in history:
                    chat_history.append({"role": "user", "parts": [{"text": user_msg}]})
                    chat_history.append({"role": "model", "parts": [{"text": bot_msg}]})
                
                chat_history.append({"role": "user", "parts": [{"text": message}]})

                gemini_response = model.generate_content(chat_history)
                return gemini_response.text
            except Exception as e:
                print(f"Error calling Gemini API: {e}")
                return "I'm sorry, I couldn't process your request. Please ask about flights, for example: 'flight from London to New York on 2025-12-25'."
        else:
            # For this example, if Gemini API isn't integrated or flight pattern isn't matched:
            return (
                "Hello! I'm your friendly Flight AI Agent 🤖. "
                "How can I help you find flights today? "
                "Try asking me something like: 'flight from Beirut to Paris on 2025-08-15'."
            )

# --- Gradio Interface Setup ---
if __name__ == "__main__":
    gr.ChatInterface(
        chatbot_response,
        chatbot=gr.Chatbot(height=500, label="Flight AI Agent"),
        textbox=gr.Textbox(placeholder="Type your flight request here...", container=False, scale=7),
        title="✈️ Flight AI Agent 🤖",
        description="I can help you find flight tickets! "
                    "Just tell me your origin, destination, and date. "
                    "For example: 'flight from Beirut to Paris on 2025-08-15'",
        theme="soft",
        examples=[
            ["flight from Beirut to Paris on 2025-08-15"],
            ["flight from New York to London on 2025-09-10"]
        ]
    ).launch()
