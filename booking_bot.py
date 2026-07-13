from google import genai
from tools.tools import ask_user_schema, get_bookings_slots_schema, book_table_schema, use_tool
from tools.ask_user import ask_user
import os
import time
from dotenv import load_dotenv


load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# for m in client.models.list():
#     name = getattr(m, "name", "")
#     methods = getattr(m, "supported_actions", None) or getattr(m, "supported_generation_methods", None) or []
#     # print broadly; easiest while debugging
#     print(name, methods)

SYSTEM_PROMPT = (
    "You are a chat bot assisting with booking a table at a restaurant. "
    "Ask the user to confirm all input details, recommend options, and keep engaging "
    "until booking is made, user stops, or no slots remain. "
    "Use 'ask_user' when more user info is needed."
)

MAX_TOOL_HOPS = 5


def generate_with_retry(messages: list[dict], retries: int = 3, delay_seconds: int = 2):
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            return client.models.generate_content(
                model="models/gemini-3.1-flash-lite",
                contents=messages,
                config={
                    "system_instruction": SYSTEM_PROMPT,
                    "temperature": 0,
                    "tools": [
                        {
                            "function_declarations": [
                                ask_user_schema,
                                get_bookings_slots_schema,
                                book_table_schema,
                            ]
                        }
                    ],
                },
            )
        except Exception as error:
            last_error = error
            is_transient = "503" in str(error) or "UNAVAILABLE" in str(error)
            if not is_transient or attempt == retries:
                raise
            print(f"⚠️ Model busy (attempt {attempt}/{retries}), retrying in {delay_seconds}s...")
            time.sleep(delay_seconds)
    raise last_error


def send_message_block(
    new_message_block: dict, messages_history: list[dict] | None = None, tool_hops: int = 0
):
    if messages_history is None:
        messages_history = []
    messages = messages_history.copy()
    messages.append(new_message_block)
    response = generate_with_retry(messages)

    ## show the text response to user
    if getattr(response, "text", None):
        print(f"✨ System Response: {response.text}\n")

    if not response.candidates:
        return messages

    # Append model output to history.
    response_block = {
        "role": "model",
        "parts": response.candidates[0].content.parts,
    }
    messages.append(response_block)

    # Check if a tool is used and process the tool result.
    messages = check_and_use_tool(messages, response, tool_hops)
    return messages

def send_message(new_message: str, messages_history: list[dict] | None = None):
    """Wrapper function to send a new (text) message to Gemini."""

    if messages_history is None:
        messages_history = []

    new_message_block = {
        "role": "user",
        "parts": [{"text": new_message}],
    }
    return send_message_block(
        new_message_block=new_message_block, messages_history=messages_history
    )

def check_and_use_tool(messages: list[dict], response, tool_hops: int = 0):
    if not response.candidates:
        return messages

    parts = response.candidates[0].content.parts
    function_call = None

    for part in parts:
        if hasattr(part, "function_call") and part.function_call:
            function_call = part.function_call
            break

    if function_call is None:
        return messages

    if tool_hops >= MAX_TOOL_HOPS:
        print("⚠️ Reached max tool hops; stopping tool loop.")
        return messages

    tool_result = use_tool(function_call)

    # Print the tool result (highlighted in green for visibility).
    print(f"🛠️ Using Tool [{function_call.name}]: \033[32m{tool_result}\033[0m\n")

    # Send the tool result back to the API.
    return send_tool_result(tool_result, function_call.name, messages, tool_hops + 1)

def send_tool_result(
    tool_result: dict,
    tool_name: str,
    messages_history: list[dict] | None = None,
    tool_hops: int = 0,
):
    """Wrapper function to send a tool result (output) back to Gemini."""

    if messages_history is None:
        messages_history = []
    
    tool_response_block = {
        "role": "tool",
        "parts": [
            {
                "function_response": {
                    "name": tool_name,
                    "response": tool_result["response"]
                }
            }
        ],
    }

    return send_message_block(
        new_message_block=tool_response_block, messages_history=messages_history, tool_hops=tool_hops
    )

if __name__ == "__main__":
    messages_history = []
    while True:
        user_message = ask_user("Tell me about the time/seats you'd like to book.")
        if user_message.strip().lower() in {"exit", "quit"}:
            print("👋 Ending booking assistant session.")
            break
        messages_history = send_message(user_message, messages_history)

