# Building with the Claude API

My code for the [Building with the Claude API](https://academy.claude.com/courses/building-with-the-claude-api) course.

## Structure

```
claude_chat/                      shared course helpers: add_user_message, add_assistant_message, chat
01_accessing_claude_with_the_api/ one folder per course section, numbered in course order
02_prompt_evaluation/
03_prompt_engineering_techniques/
04_tool_use/
```

Lessons stay simple and close to the course code. Helpers used by more than one lesson go in
`claude_chat/` instead of being copied into each `main.py`.

## Setup

```
pip install -r requirements.txt   # installs claude_chat in editable mode
cp .env.example .env              # then add your ANTHROPIC_API_KEY
python 02_prompt_evaluation/main.py
```

## New lesson

1. Create `NN_section_name/main.py`.
2. `from claude_chat import add_user_message, add_assistant_message, chat`

## End of course

Run `/clean-code-review` in Claude Code on the whole repo. It refactors the code with
OOP / SOLID / design patterns and adds a `Category: Term` + `Why:` comment for each decision.
