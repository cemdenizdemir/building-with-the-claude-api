"""Lesson: tool use — without tools Claude cannot answer questions that need live data or take actions.

Project: a reminder system. Claude needs three tools (built one at a time in the next lessons):
1. get the current date and time
2. add a duration to a date and time
3. set a reminder
"""

import json
from datetime import datetime, timedelta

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


def add_duration_to_datetime(datetime_str, duration=0, unit="days", input_format="%Y-%m-%d"):
    date = datetime.strptime(datetime_str, input_format)

    if unit == "seconds":
        new_date = date + timedelta(seconds=duration)
    elif unit == "minutes":
        new_date = date + timedelta(minutes=duration)
    elif unit == "hours":
        new_date = date + timedelta(hours=duration)
    elif unit == "days":
        new_date = date + timedelta(days=duration)
    elif unit == "weeks":
        new_date = date + timedelta(weeks=duration)
    elif unit == "months":
        month = date.month + duration
        year = date.year + (month - 1) // 12
        month = (month - 1) % 12 + 1
        new_date = date.replace(year=year, month=month)
    elif unit == "years":
        new_date = date.replace(year=date.year + duration)
    else:
        raise ValueError(f"Unsupported time unit: {unit}")

    return new_date.strftime("%A, %B %d, %Y %I:%M:%S %p")


def set_reminder(content, timestamp):
    print(f"Setting the following reminder for {timestamp}: {content}")


add_duration_to_datetime_schema = ToolParam(
    {
        "name": "add_duration_to_datetime",
        "description": "Adds a specified duration to a datetime string and returns the resulting datetime in a detailed format. This tool converts an input datetime string to a Python datetime object, adds the specified duration in the requested unit, and returns a formatted string of the resulting datetime. It handles various time units including seconds, minutes, hours, days, weeks, months, and years, with special handling for month and year calculations to account for varying month lengths and leap years. The output is always returned in a detailed format that includes the day of the week, month name, day, year, and time with AM/PM indicator (e.g., 'Thursday, April 03, 2025 10:30:00 AM').",
        "input_schema": {
            "type": "object",
            "properties": {
                "datetime_str": {
                    "type": "string",
                    "description": "The input datetime string to which the duration will be added. This should be formatted according to the input_format parameter.",
                },
                "duration": {
                    "type": "number",
                    "description": "The amount of time to add to the datetime. Can be positive (for future dates) or negative (for past dates). Defaults to 0.",
                },
                "unit": {
                    "type": "string",
                    "description": "The unit of time for the duration. Must be one of: 'seconds', 'minutes', 'hours', 'days', 'weeks', 'months', or 'years'. Defaults to 'days'.",
                },
                "input_format": {
                    "type": "string",
                    "description": "The format string for parsing the input datetime_str, using Python's strptime format codes. For example, '%Y-%m-%d' for '2025-04-03', or '%Y-%m-%d %H:%M:%S' for '2025-04-03 10:30:00'. Defaults to '%Y-%m-%d'.",
                },
            },
            "required": ["datetime_str"],
        },
    }
)

set_reminder_schema = ToolParam(
    {
        "name": "set_reminder",
        "description": "Creates a timed reminder that will notify the user at the specified time with the provided content. This tool schedules reminders for future events, tasks, or appointments. The reminder system will store the content and timestamp, then trigger a notification when the specified time arrives. Use this tool when users express intents like 'remind me later', 'set a reminder', or 'notify me about this at a certain time'.",
        "input_schema": {
            "type": "object",
            "properties": {
                "content": {
                    "type": "string",
                    "description": "The message text that will be displayed in the reminder notification. This should contain the specific information or task the user wants to be reminded about.",
                },
                "timestamp": {
                    "type": "string",
                    "description": "The exact date and time when the reminder should be triggered, formatted as an ISO 8601 timestamp (YYYY-MM-DDTHH:MM:SS) or a Unix timestamp. The system will trigger the notification at this specified time.",
                },
            },
            "required": ["content", "timestamp"],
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
    elif tool_name == "add_duration_to_datetime":
        return add_duration_to_datetime(**tool_input)
    elif tool_name == "set_reminder":
        return set_reminder(**tool_input)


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
        response = chat(
            messages,
            tools=[
                get_current_datetime_schema,
                add_duration_to_datetime_schema,
                set_reminder_schema,
            ],
            return_message=True,
        )
        add_assistant_message(messages, response)
        print(text_from_message(response))

        if response.stop_reason != "tool_use":
            break

        tool_results = run_tools(response)
        add_user_message(messages, tool_results)

    return messages


messages = []
add_user_message(messages, "Set a reminder for my doctors appointment. Its 177 days after Jan 1st, 2050.")
run_conversation(messages)


# Fine grained tool calling: stream the tool arguments as Claude generates them.
# By default the API buffers chunks until a complete top-level key is valid against the schema,
# so users see pauses and then bursts. Turning on fine grained streaming sends chunks right away,
# but the JSON can be invalid, so the code has to handle that.
save_article_schema = ToolParam(
    {
        "name": "save_article",
        "description": "Saves a scholarly journal article",
        "input_schema": {
            "type": "object",
            "properties": {
                "abstract": {"type": "string", "description": "Abstract of the article"},
                "meta": {
                    "type": "object",
                    "properties": {
                        "word_count": {"type": "integer", "description": "Word count of the article"},
                    },
                },
            },
            "required": ["abstract", "meta"],
        },
    }
)

# One flag on the tool schema turns it on
fine_grained_save_article_schema = {**save_article_schema, "eager_input_streaming": True}


def stream_tool_arguments(messages, tools):
    current_args = None
    with client.messages.stream(model=model, max_tokens=1000, messages=messages, tools=tools) as stream:
        try:
            for chunk in stream:
                if chunk.type == "input_json":
                    print(chunk.partial_json)  # just the new piece of JSON
                    current_args = chunk.snapshot  # all the arguments so far, parsed into a dict
        except ValueError as error:
            # Invalid JSON means the arguments are incomplete, so do not run the tool with them
            print(f"Invalid tool arguments: {error}")
            return None
    return current_args
