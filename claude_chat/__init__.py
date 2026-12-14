"""Shared helpers from the course, imported by every lesson.

    from claude_chat import add_user_message, add_assistant_message, chat, text_from_message
"""

from anthropic import Anthropic
from anthropic.types import Message
from dotenv import load_dotenv

load_dotenv()

client = Anthropic()
model = "claude-haiku-4-5"


def add_user_message(messages, message):
    # message can be a string, a list of content blocks, or a full Message object
    content = message.content if isinstance(message, Message) else message
    messages.append({"role": "user", "content": content})


def add_assistant_message(messages, message):
    content = message.content if isinstance(message, Message) else message
    messages.append({"role": "assistant", "content": content})


def chat(messages, system=None, stop_sequences=[], tools=None, return_message=False):
    params = {
        "model": model,
        "max_tokens": 1000,
        "messages": messages,
        "stop_sequences": stop_sequences,
    }
    if system:
        params["system"] = system
    if tools:
        params["tools"] = tools

    message = client.messages.create(**params)
    # Default stays text only so earlier lessons keep working
    return message if return_message else text_from_message(message)


def text_from_message(message):
    return "\n".join(block.text for block in message.content if block.type == "text")
