"""Lesson: tool use — without tools Claude cannot answer questions that need live data or take actions.

Project: a reminder system. Claude needs three tools (built one at a time in the next lessons):
1. get the current date and time
2. add a duration to a date and time
3. set a reminder
"""

import json
from datetime import datetime

from anthropic.types import ToolParam
from claude_chat import (
    add_assistant_message,
    add_user_message,
    chat,
    client,
    model,
    text_from_message,
)


def get_current_datetime(date_format="%Y-%m-%d %H:%M:%S"):
    if not date_format:
        raise ValueError("date_format cannot be empty")
    return datetime.now().strftime(date_format)


get_current_datetime_schema = ToolParam(
    {
        "name": "get_current_datetime",
        "description": "Returns the current date and time formatted according to the specified format",
        "input_schema": {
            "type": "object",
            "properties": {
                "date_format": {
                    "type": "string",
                    "description": "A string specifying the format of the returned datetime. Uses Python's strftime format codes.",
                    "default": "%Y-%m-%d %H:%M:%S",
                }
            },
            "required": [],
        },
    }
)


print(get_current_datetime())
print(get_current_datetime("%H:%M"))

messages = []
add_user_message(messages, "What's the weather in San Francisco, California?")
print(chat(messages))

messages = []
add_user_message(messages, "Set a reminder for my doctor's appointment. It's a week from Thursday.")
print(chat(messages))

# Handling message blocks: pass the schemas with `tools`
messages = []
add_user_message(messages, "What is the exact time, formatted as HH:MM:SS?")

response = client.messages.create(
    model=model,
    max_tokens=1000,
    messages=messages,
    tools=[get_current_datetime_schema],
)

# With a tool call, response.content is a list of blocks: a text block and a tool_use block
for block in response.content:
    print(block)

# Claude stores no history, so keep the whole content list (text and tool_use blocks)
messages.append({"role": "assistant", "content": response.content})

# Sending tool results: find the tool_use block by its type, not its position
tool_use = next(block for block in response.content if block.type == "tool_use")

# tool_use.input is a dict of arguments, so unpack it into keyword arguments
result = get_current_datetime(**tool_use.input)

# The result goes back in a user message; tool_use_id must match the tool_use block's id
messages.append(
    {
        "role": "user",
        "content": [
            {
                "type": "tool_result",
                "tool_use_id": tool_use.id,
                "content": result,
                "is_error": False,
            }
        ],
    }
)

# Keep passing the schema, Claude needs it to read the tool blocks in the history
response = client.messages.create(
    model=model,
    max_tokens=1000,
    messages=messages,
    tools=[get_current_datetime_schema],
)
print(response.content[0].text)


# Implementing multiple turns: run every tool Claude asks for, loop until it stops asking
def run_tool(tool_name, tool_input):
    # Route the tool name to its function. New tools get an elif here, the loop stays the same
    if tool_name == "get_current_datetime":
        return get_current_datetime(**tool_input)


def run_tools(message):
    tool_requests = [block for block in message.content if block.type == "tool_use"]
    tool_result_blocks = []

    for tool_request in tool_requests:
        try:
            tool_output = run_tool(tool_request.name, tool_request.input)
            tool_result_block = {
                "type": "tool_result",
                "tool_use_id": tool_request.id,
                "content": json.dumps(tool_output),
                "is_error": False,
            }
        except Exception as e:
            # Every request needs a result, so report the error back to Claude
            tool_result_block = {
                "type": "tool_result",
                "tool_use_id": tool_request.id,
                "content": f"Error: {e}",
                "is_error": True,
            }

        tool_result_blocks.append(tool_result_block)

    return tool_result_blocks


def run_conversation(messages):
    while True:
        response = chat(messages, tools=[get_current_datetime_schema], return_message=True)
        add_assistant_message(messages, response)
        print(text_from_message(response))

        if response.stop_reason != "tool_use":
            break

        tool_results = run_tools(response)
        add_user_message(messages, tool_results)

    return messages


messages = []
add_user_message(messages, "What is the exact time, formatted as HH:MM:SS?")
run_conversation(messages)
