# Claude Chatbot

A small command line chatbot built on the Claude API with the official Python SDK. It is a learning build that follows the habits a customer facing prototype needs: safe key handling, clear errors, cost visibility, and streaming replies.

## Features

- **Multi-turn conversation.** The API is stateless, so the app keeps a history list and sends it with every call.
- **System prompt with a scope rule.** Claude acts as a beginner Python tutor and politely declines off-topic requests.
- **Error handling by type.** A bad key, rate limits, rejected requests (such as no credits), network failures, and server errors each get a clear message. The failed message is removed from history so the next call still works.
- **Token and cost tracking.** Every turn prints input tokens, output tokens, the turn cost, and the session total.
- **Streaming.** Replies appear word by word as Claude writes them.
- **Model switching from settings.** Change one line in `.env` to switch between Haiku, Sonnet, and Opus.
- **Clean exit.** Type quit or press Ctrl+C.

## Key safety

- The API key lives only in `.env` and is loaded at runtime with python-dotenv.
- `.gitignore` keeps `.env` and `.venv` out of Git.
- `.cursorignore` keeps `.env` away from Cursor's AI features.
- The key belongs to a dedicated workspace, and the account uses prepaid credits with auto-reload off, so the worst case spend is capped.

## Requirements

- Python 3.12 or newer
- A Claude API key from the Claude Console, with credits on the account

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy the template to create your own `.env` file:

```powershell
Copy-Item .env.example .env
```

Then open `.env` and replace `your-key-here` with your real key.

## Run

```powershell
python chat.py
```

Example session:

```
Chat with Claude. Type quit to exit.
You: What is a list?
Claude: A list in Python is an ordered collection...
[in: 200 | out: 100 | turn: $0.000070 | session: $0.000070]
```

## How it works

1. Read your message and add it to `history` with the role `user`.
2. Open a stream with `client.messages.stream()`, sending the model, system prompt, and full history.
3. Print each text chunk as it arrives.
4. Get the final message, keep only its text blocks, and add the reply to `history` with the role `assistant`.
5. Read `response.usage` to calculate and print the cost.

## Configuration

Choose the model in `.env`:

```
CLAUDE_MODEL=claude-haiku-5-5
```

Supported values are `claude-haiku-5-5`, `claude-sonnet-5-5`, and `claude-opus-5-5`. If the setting is missing, the app uses Haiku.

Prices live in the `MODEL_PRICES` table near the top of `chat.py`, in dollars per million tokens. The model and its prices always come from the same entry, so cost tracking stays correct when you switch. To add a model, add a line to the table and check its prices on Anthropic's pricing page. If `CLAUDE_MODEL` names a model that isn't in the table, the app stops with a clear message.

## Project files

| File | Purpose |
|------|---------|
| `chat.py` | The chatbot |
| `requirements.txt` | Pinned package versions for setup |
| `.env.example` | Template showing the required setting, with a fake value |
| `.env` | Your API key (never committed) |
| `.gitignore` | Keeps secrets and the virtual environment out of Git |
| `.cursorignore` | Keeps the key away from Cursor's AI |
| `INTENT.md` | Why this project exists and what success means |
| `PLAN.md` | Steps completed and what comes next |
