import anthropic
from dotenv import load_dotenv

# Load ANTHROPIC_API_KEY from the .env file into the environment
load_dotenv()

# Client that talks to the Anthropic API (finds the API key on its own)
client = anthropic.Anthropic()

# Model used for every request
model = "claude-haiku-5-5"

# Full conversation, resent on every request (the API keeps no memory)
history = []

# Rules for how Claude behaves for the whole conversation
system_prompt = """
Role: You are a friendly technical trainer who teaches beginners.
Rules: Keep every lesson under 200 words. Use plain text only, no Markdown symbols like # or *.
Method: Explain the idea in simple words, give one short example, then end with one question that checks understanding.
"""


def add_user_message(history, text):
    """Add a user message to the conversation history.

    Args:
        history: The list of messages in the conversation.
        text: The user's message.
    """
    history.append({"role": "user", "content": text})


def add_assistant_message(history, text):
    """Add Claude's reply to the conversation history.

    Args:
        history: The list of messages in the conversation.
        text: Claude's reply text.
    """
    history.append({"role": "assistant", "content": text})


def stream_chat(history):
    """Send the conversation to Claude and print the reply as it streams.

    Prints each chunk of text as soon as it arrives, warns if the reply
    was cut off by max_tokens, and returns the full reply text so it can
    be saved to history.

    Args:
        history: The list of messages in the conversation.

    Returns:
        The text of Claude's reply, or None if no text block came back.
    """
    # Open a streaming request; the connection closes when the block ends
    with client.messages.stream(
        model=model,
        max_tokens=1000,
        messages=history,
        system=system_prompt,
    ) as stream:
        # text_stream yields only the text chunks, skipping other events
        for text in stream.text_stream:
            # end="" keeps chunks on one line; flush=True shows each one right away
            print(text, end="", flush=True)

        # Full Message object (content, stop_reason, usage) once streaming ends
        final_message = stream.get_final_message()

    print("\n")

    # max_tokens means the reply hit the length limit and is incomplete
    if final_message.stop_reason == "max_tokens":
        print("[Reply was cut off. Ask me to continue.]\n")

    # Content can include thinking blocks, so return only the text block
    for block in final_message.content:
        if block.type == "text":
            return block.text


if __name__ == "__main__":
    print("Lesson bot. Type a topic, or 'quit' to exit.\n")

    # Keep chatting until the user types quit
    while True:
        user_input = input("You: ")

        # .lower() lets Quit or QUIT work too
        if user_input.lower() == "quit":
            break

        # Save the user's turn, stream the reply, then save Claude's turn
        add_user_message(history, user_input)

        print("\nBot: ", end="")
        answer = stream_chat(history)

        add_assistant_message(history, answer)