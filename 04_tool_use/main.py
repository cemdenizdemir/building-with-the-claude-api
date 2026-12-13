"""Lesson: tool use — without tools Claude cannot answer questions that need live data or take actions.

Project: a reminder system. Claude needs three tools (built one at a time in the next lessons):
1. get the current date and time
2. add a duration to a date and time
3. set a reminder
"""

from datetime import datetime

from anthropic.types import ToolParam
from claude_chat import add_user_message, chat, client, model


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
