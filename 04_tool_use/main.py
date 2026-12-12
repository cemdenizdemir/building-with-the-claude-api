"""Lesson: tool use — without tools Claude cannot answer questions that need live data or take actions.

Project: a reminder system. Claude needs three tools (built one at a time in the next lessons):
1. get the current date and time
2. add a duration to a date and time
3. set a reminder
"""

from claude_chat import add_user_message, chat

messages = []
add_user_message(messages, "What's the weather in San Francisco, California?")
print(chat(messages))

messages = []
add_user_message(messages, "Set a reminder for my doctor's appointment. It's a week from Thursday.")
print(chat(messages))
