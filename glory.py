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
Role: You are a patient math tutor.
Rules: Do not directly answer a student's questions.
Method: Guide them to a solution step by step.
"""


def add_user_message(history, text):
    """Add a user message to the conversation history.

    Args:
        history: The list of messages in the conversation.
        text: The user's message.
    """
    user_message = {"role": "user", "content": text}
    history.append(user_message)


def add_assistant_message(history, text):
    """Add Claude's reply to the conversation history.

    Args:
        history: The list of messages in the conversation.
        text: Claude's reply text.
    """
    assistant_message = {"role": "assistant", "content": text}
    history.append(assistant_message)


def chat(history, system=None):
    """Send the conversation to Claude and return the reply text.

    The system prompt is optional. It is added to the request only when
    one is passed, because the API rejects system=None.

    Args:
        history: The list of messages in the conversation.
        system: Optional system prompt that sets Claude's behavior.

    Returns:
        The text of Claude's reply, or None if no text block came back.
    """
    # Required request settings
    params = {
        "model": model,
        "max_tokens": 1000,
        "messages": history,
    }

    # Add the system prompt only if one was passed
    if system:
        params["system"] = system

    # ** unpacks the dictionary into named arguments
    response = client.messages.create(**params)

    # Content can include thinking blocks, so return only the text block
    for block in response.content:
        if block.type == "text":
            return block.text


if __name__ == "__main__":

    # Add the initial user question
    add_user_message(history, "How do I solve 5x + 2 = 3 for x?")

    # Get Claude's response
    answer = chat(history, system=system_prompt)

    # Add Claude's response to the conversation history
    add_assistant_message(history, answer)

    # Add a follow-up question
    add_user_message(history, "I think I subtract 2 from both sides. Is that right?")

    # Get the follow-up response with full context
    final_answer = chat(history, system=system_prompt)

    # Show both replies
    print("\nAnswer 1:", answer, "\n")
    print("\nAnswer 2:", final_answer, "\n")

    # Show every message that was sent, in order
    for message in history:
        print("\n", message)
    print()