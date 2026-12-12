"""Lesson: tool use intro — without tools Claude cannot answer questions that need live data."""

from claude_chat import add_user_message, chat

messages = []
add_user_message(messages, "What's the weather in San Francisco, California?")
print(chat(messages))
