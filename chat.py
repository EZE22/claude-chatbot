"""A simple command-line chatbot that talks to Claude."""

import anthropic
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic()
history = []

# Haiku 5.5 prices, converted from "per million tokens" to "per one token"
INPUT_PRICE = 0.10 / 1_000_000
OUTPUT_PRICE = 0.50 / 1_000_000
total_cost = 0.0

# Standing instructions Claude follows on every turn
SYSTEM_PROMPT = (
    "You are a patient Python tutor for beginners. "
    "Only help with Python and programming questions. "
    "If the user asks about anything else, politely say you only help with Python "
    "and suggest a Python question they could ask instead. "
    "Explain in plain words, include a short Python code example when it helps, "
    "and keep every answer under 4 sentences."
)

print("Chat with Claude. Type quit to exit.")

while True:
    # Ctrl+C raises KeyboardInterrupt; catch it and exit cleanly
    try:
        user_input = input("You: ")
    except KeyboardInterrupt:
        print("\nGoodbye!")
        break

    if user_input.lower() == "quit":
        break

    history.append({"role": "user", "content": user_input})

    # Try the call; if it fails, show a friendly message and keep chatting
    try:
        # end="" means don't start a new line after printing
        # flush=True means show it on screen right away, not later
        print("Claude: ", end="", flush=True)

        with client.messages.stream(
            model="claude-haiku-5-5",
            max_tokens=2000,
            system=SYSTEM_PROMPT,
            messages=history,
        ) as stream:
            for text in stream.text_stream:
                # Print each piece on the same line, immediately
                print(text, end="", flush=True)

            response = stream.get_final_message()
        
        print()

    except anthropic.AuthenticationError:
        print("Error: your API key is missing or invalid. Check your .env file.")
        history.pop()
        continue

    except anthropic.RateLimitError:
        print("Error: rate limit hit. Wait a minute and try again.")
        history.pop()
        continue

    except anthropic.BadRequestError as e:
        print("Error: request rejected:", e.message)
        history.pop()
        continue

    except anthropic.APIConnectionError:
        print("Error: could not reach Anthropic. Check your internet connection.")
        history.pop()
        continue

    except anthropic.APIStatusError as e:
        print("Error: Anthropic returned status", e.status_code)
        history.pop()
        continue

    # Collect only the text blocks for history; skip thinking blocks
    reply = ""
    for block in response.content:
        if block.type == "text":
            reply += block.text

    history.append({"role": "assistant", "content": reply})

    usage = response.usage
    turn_cost = usage.input_tokens * INPUT_PRICE + usage.output_tokens * OUTPUT_PRICE
    total_cost += turn_cost

    print(f"[in: {usage.input_tokens} | out: {usage.output_tokens} | "
          f"turn: ${turn_cost:.6f} | session: ${total_cost:.6f}]")