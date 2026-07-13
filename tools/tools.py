import json

from tools.ask_user import ask_user
from tools.book_table import book_table
from tools.get_bookings_slots import get_bookings_slots

def load_schema(schema_path: str):
    with open(schema_path, "r") as file:
        schema = json.load(file)
    return schema


##LOAD EACH OF THE TOOL SCHEMA
ask_user_schema = load_schema("tools/schema/ask_user.json")
get_bookings_slots_schema = load_schema("tools/schema/get_bookings_slots.json")
book_table_schema = load_schema("tools/schema/book_table.json")


def use_tool(tool_call) -> dict:
    """
    Executes a Gemini function call and returns tool response payload.
    Supports both object-style and dict-style tool_call.
    """

    tool_name = getattr(tool_call, "name", None)
    tool_args = getattr(tool_call, "args", None)

    if not tool_name:
        raise ValueError("Invalid tool call: missing tool name")

    if tool_args is None:
        tool_args = {}

    if tool_name == "ask_user":
        result = ask_user(input_prompt=tool_args["input_prompt"])

    elif tool_name == "get_bookings_slots":
        result = get_bookings_slots(
            member_count = tool_args["member_count"],
            time = tool_args["time"]
        )
    
    elif tool_name == "book_table":
        result = book_table(
            table_name=tool_args["table_name"],
            time=tool_args["time"],
            reservation_name=tool_args["reservation_name"]
        )
    
    else:
        raise ValueError(f"Unknown tool: {tool_name}")

    return {
        "name": tool_name,
        "response": {
            "result": result
        }
    }


    