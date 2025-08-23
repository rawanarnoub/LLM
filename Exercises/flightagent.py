import os
import re
import datetime
from dotenv import load_dotenv
from dateutil.parser import parse, ParserError
import requests
import random

from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.messages import HumanMessage, AIMessage

import gradio as gr


load_dotenv()

# Set up your API keys
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY not found in environment variables. Please set it in a .env file.")


import os
import re
import datetime
from dotenv import load_dotenv
from dateutil.parser import parse, ParserError # Import parse and ParserError
import requests # Added for hypothetical API calls
import random # Added for dynamic dummy data generation

# Langchain and Google Generative AI imports
from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.messages import HumanMessage, AIMessage

# Gradio import
import gradio as gr

# --- 1. Configuration and Environment Variables ---
load_dotenv()

# Set up your API keys
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
# Ensure GOOGLE_API_KEY is set in your .env file
if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY not found in environment variables. Please set it in a .env file.")

# LangSmith Configuration (Optional but Recommended for Tracking)
# Set these in your .env file to enable LangSmith tracking:
# LANGCHAIN_TRACING_V2=true
# LANGCHAIN_API_KEY="your_langsmith_api_key_here"
# LANGCHAIN_PROJECT="flight-agent-project"
# LANGCHAIN_ENDPOINT="https://api.smith.langchain.com"

# --- 2. Define the Tools for the AI Agent ---

# Dummy Flight Data and Booking Status
# This data is primarily for demonstration. The flight_search tool will also
# generate dynamic dummy data if a specific match is not found here.
# This data does NOT reflect real-time flight availability.
FLIGHT_DATA = {
    ("beirut", "paris", "2025-08-15"): [
        {"airline": "Transavia", "price": "$615", "stops": 0, "duration": "5 hr 0 min", "url": "https://www.google.com/travel/flights?q=BEY-ORY-2025-08-15-TR"},
        {"airline": "MEA", "price": "$881", "stops": 0, "duration": "4 hr 40 min", "url": "https://www.google.com/travel/flights?q=BEY-CDG-2025-08-15-MEA"},
        {"airline": "Pegasus", "price": "$591", "stops": 1, "duration": "11 hr 10 min", "layover": "5 hr 30 min in Istanbul (SAW)", "url": "https://www.google.com/travel/flights?q=BEY-SAW-2025-08-15-PC"},
    ],
    ("new york", "london", "2025-09-10"): [
        {"airline": "British Airways", "price": "$750", "stops": 0, "duration": "7 hr 0 min", "url": "https://www.google.com/travel/flights?q=JFK-LHR-2025-09-10-BA"},
        {"airline": "Virgin Atlantic", "price": "$780", "stops": 0, "duration": "6 hr 50 min", "url": "https://www.google.com/travel/flights?q=JFK-LHR-2025-09-10-VS"},
    ],
}
BOOKING_STATUS = {} # Simulates a simple booking database

# Helper function to generate dynamic dummy flights
def _generate_dummy_flights(origin_city: str, destination_city: str, date_str: str, num_flights: int = 3):
    airlines = ["AirConnect", "SkyLink", "GlobalJet", "FlyFast", "VoyageAir"]
    flights = []
    for i in range(num_flights):
        airline = random.choice(airlines)
        price = f"${random.randint(200, 1500)}"
        stops = random.choice([0, 1, 2])
        duration_hrs = random.randint(2, 15)
        duration_mins = random.randint(0, 59)
        duration = f"{duration_hrs} hr {duration_mins} min"

        layover = None
        if stops > 0:
            layover_cities = ["Dubai (DXB)", "Istanbul (IST)", "Frankfurt (FRA)", "Amsterdam (AMS)", "Paris (CDG)"]
            layover_duration_hrs = random.randint(1, 8)
            layover_duration_mins = random.randint(0, 59)
            layover = f"{layover_duration_hrs} hr {layover_duration_mins} min in {random.choice(layover_cities)}"

        flight_url = f"https://www.google.com/travel/flights?q={origin_city.upper()}-{destination_city.upper()}-{date_str}-{airline.replace(' ', '')}"

        flights.append({
            "airline": airline,
            "price": price,
            "stops": stops,
            "duration": duration,
            "layover": layover,
            "url": flight_url
        })
    return flights


@tool
def flight_search(origin: str, destination: str, date: str) -> str:
    """
    Searches for available flights from an origin city to a destination city on a specific date.
    This tool currently uses simulated data. To perform live searches, you would integrate a
    third-party flight API here. The date can be provided in various formats
    (e.g., "2025-08-15", "Aug 15 2025", "15/08/2025", "next Friday").

    Args:
        origin (str): The departure city (e.g., "Beirut", "New York").
        destination (str): The arrival city (e.g., "Paris", "London").
        date (str): The departure date in any common format (e.g., "2025-08-15", "Aug 15 2025", "15/08/2025").

    Returns:
        str: A formatted string listing available flights or a message indicating no flights found.
    """
    print(f"Tool Call: flight_search(origin='{origin}', destination='{destination}', date='{date}')")

    # Normalize inputs for lookup and processing
    origin_norm = origin.lower()
    destination_norm = destination.lower()

    # Attempt to parse the date flexibly using dateutil.parser
    try:
        # parsed_date will be a datetime object. We convert it to YYYY-MM-DD string.
        parsed_date = parse(date, fuzzy_with_tokens=False).strftime("%Y-%m-%d")
    except ParserError:
        return (f"I couldn't understand the date '{date}'. "
                "Please provide the date in a clear format like YYYY-MM-DD, Month Day Year, or DD/MM/YYYY.📆")



    flights = FLIGHT_DATA.get((origin_norm, destination_norm, parsed_date))

    if not flights:
        # Generate dynamic dummy flights if no static match
        flights = _generate_dummy_flights(origin_norm, destination_norm, parsed_date)
        print(f"Generated {len(flights)} dynamic dummy flights.")


    if flights:
        response_lines = [f"Here are some flights from {origin.title()} to {destination.title()} on {parsed_date}:"]
        # Add a note about data source if it's dynamically generated or from static dummy
        if (origin_norm, destination_norm, parsed_date) not in FLIGHT_DATA:
             response_lines[0] += " (Generated Demo Data)"
        else:
            response_lines[0] += " (Simulated Data)"

        for i, flight in enumerate(flights):
            layover_info = f" (Layover: {flight.get('layover', 'N/A')})" if flight.get('layover') else ""
            response_lines.append(
                f"{i+1}. Airline: **{flight['airline']}**, Price: **{flight['price']}**, "
                f"Stops: {flight['stops']}, Duration: {flight['duration']}"
                f"{layover_info} [More Info]({flight['url']})"
            )
        response_lines.append("\nTo book a flight, tell me the flight number you want to book. For example: 'Book flight 1'.")
        return "\n".join(response_lines)
    else:
        # This case should be rare with dynamic generation, but kept for completeness
        return (f"I couldn't find any flights from {origin.title()} to {destination.title()} on {parsed_date}. "
                "Please try different dates or locations. 🧐")

@tool
def book_flight(flight_number: int, origin: str, destination: str, date: str) -> str:
    """
    Simulates booking a flight based on a flight number from a previous search.
    Requires the origin, destination, and date to confirm the flight context.
    This tool uses simulated data and does not perform live bookings.

    Args:
        flight_number (int): The 1-based index of the flight from the search results.
        origin (str): The departure city.
        destination (str): The arrival city.
        date (str): The departure date in YYYY-MM-DD format (after parsing).

    Returns:
        str: A confirmation message or an error if booking fails.
    """
    print(f"Tool Call: book_flight(flight_number={flight_number}, origin='{origin}', destination='{destination}', date='{date}')")

    # Normalize inputs for lookup
    origin_norm = origin.lower()
    destination_norm = destination.lower()

    # Re-parse date to ensure it's in a consistent YYYY-MM-DD format for key lookup
    try:
        parsed_date = parse(date).strftime("%Y-%m-%d")
    except ParserError:
        return "Internal error: Could not re-parse date for booking. Please try searching again. 🗓️"

    # For booking, we rely on the same logic as search to identify the 'available' flights
    # This means dynamic generation also applies to "booking" for consistency
    flights = FLIGHT_DATA.get((origin_norm, destination_norm, parsed_date))
    if not flights:
        flights = _generate_dummy_flights(origin_norm, destination_norm, parsed_date)


    if flights and 1 <= flight_number <= len(flights):
        selected_flight = flights[flight_number - 1]
        booking_id = f"BOOK-{os.urandom(4).hex()}"
        BOOKING_STATUS[booking_id] = {
            "flight": selected_flight,
            "origin": origin,
            "destination": destination,
            "date": parsed_date,
            "status": "confirmed"
        }
        return (
            f"Successfully booked flight {flight_number}: {selected_flight['airline']} "
            f"from {origin.title()} to {destination.title()} on {parsed_date} "
            f"for {selected_flight['price']}. Your booking ID is **{booking_id}**. "
            "Please note this is a simulated booking. 🧑‍💻"
        )
    else:
        return "Could not book the flight. Please ensure the flight number, origin, destination, and date are correct and match a previous search result from the simulated data. 🚫"

@tool
def create_complaint_file(complaint_text: str) -> str:
    """
    Writes a customer complaint to a text file.

    Args:
        complaint_text (str): The full text of the customer's complaint.

    Returns:
        str: A confirmation message with the filename.
    """
    print(f"Tool Call: create_complaint_file(complaint_text='{complaint_text[:50]}...')")

    if not os.path.exists("complaints"):
        os.makedirs("complaints")

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"complaints/complaint_{timestamp}.txt"
    try:
        with open(filename, "w") as f:
            f.write(complaint_text)
        return f"Your complaint has been successfully recorded in the file: `{filename}`. We will review it shortly. 📝"
    except Exception as e:
        return f"Failed to record your complaint due to an error: {e}. Please try again. 😢"

# List of tools available to the agent
tools = [flight_search, book_flight, create_complaint_file]

# --- 3. Set up the Langchain Agent ---

# Initialize the Chat Model
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash-preview-05-20", temperature=0)

# Create the Prompt Template
prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a helpful AI flight planning assistant. "
            "Your main goal is to help users find flights, book them, or record their complaints. "
            "Always be polite and clear. "
            "When searching for flights, always ask for origin, destination, and date if not provided. "
            "**Important**: Flight search and booking results are based on **simulated/dummy data** for demonstration. "
            "For real-time results, you'd need to integrate a third-party flight search API. "
            "You can accept dates in various natural language formats like 'August 15, 2025', '15/08/2025', 'tomorrow', 'next week', etc. "
            "When a flight search is successful, remind the user they can book by saying 'To book a flight, tell me the flight number you want to book. For example: 'Book flight 1'. '"
            "If no flights are found, clearly state that the search is based on simulated data. If a specific flight is requested that is not in the dummy data, tell the user that. ✈️"
        ),
        MessagesPlaceholder("chat_history", optional=True),
        ("human", "{input}"),
        MessagesPlaceholder("agent_scratchpad"),
    ]
)

# Create the Tool-Calling Agent
agent = create_tool_calling_agent(llm, tools, prompt)

# Create the Agent Executor
agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True, handle_parsing_errors=True)

# --- 4. Gradio Interface ---

def chat_with_agent(message: str, history: list) -> str:
    chat_history = []
    for human_msg, ai_msg in history:
        chat_history.append(HumanMessage(content=human_msg))
        chat_history.append(AIMessage(content=ai_msg))

    try:
        response = agent_executor.invoke({
            "input": message,
            "chat_history": chat_history
        })
        return response["output"]
    except Exception as e:
        print(f"Error invoking agent: {e}")
        return "I apologize, but I encountered an internal error. Could you please rephrase your request or try again? ❌"

BOOKING_STATUS = {}

if __name__ == "__main__":
    gr.ChatInterface(
        chat_with_agent,
        chatbot=gr.Chatbot(height=500, label="Flight AI Agent"),
        textbox=gr.Textbox(placeholder="Ask me about flights or register a complaint...", container=False, scale=7),
        title="✈️ Flight Planning AI Agent 🤖",
        description=(
            "Hello! I'm your AI Flight Planning Agent. "
            "I can help you find flights"
            "book them (example: 'Book flight 1'), or "
            "record your complaints (example: 'I want to complain about a very long delay on my last flight'). "
        ),
        theme="soft",
        examples=[
            "Find a flight from New York to London on 2025-09-10",
            "Find a flight from Beirut to Paris this Friday",
            "I have a complaint: My baggage was lost on my last trip."
        ]
    ).launch()

