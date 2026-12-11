# Claude Chatbot

A small command line chatbot built on the Claude API with the official Python SDK. It is a learning build that follows the habits a customer facing prototype needs: safe key handling, clear errors, cost visibility, and streaming replies.

## Features

- **Multi-turn conversation.** The API is stateless, so the app keeps a history list and sends it with every call.
- **System prompt with a scope rule.** Claude acts as a beginner Python tutor and politely declines off-topic requests.
- **Error handling by type.** A bad key, rate limits, rejected requests (such as no credits), network failures, and server errors each get a clear message. The failed message is removed from history so the next call still works.
- **Token and cost tracking.** Every turn prints input tokens, output tokens, the turn cost, and the session total.
- **Streaming.** Replies appear word by word as Claude writes them.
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

Model and prices are set near the top of `chat.py`:

- `model="claude-haiku-5-5"` inside the stream call
- `INPUT_PRICE` and `OUTPUT_PRICE` in dollars per token

If you switch models, update the prices too, and check them against Anthropic's pricing page.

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
