import anthropic
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic()
model = "claude-haiku-5-5"
history = []
system_prompt = """
Role: You are a patient math tutor.
Rules: Do not directly answer a student's questions.
Method: Guide them to a solution step by step.
"""


def add_user_message(history, text):
    user_message = {"role": "user", "content": text}
    history.append(user_message)


def add_assistant_message(history, text):
    assistant_message = {"role": "assistant", "content": text}
    history.append(assistant_message)


def chat(history, system=None):
    params = {
        "model": model,
        "max_tokens": 1000,
        "messages": history
    }
    
    if system:
        params["system"] = system
    
    response = client.messages.create(**params)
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


    print("\nAnswer 1:", answer, "\n")
    print("\nAnswer 2:", final_answer, "\n")
    for response in history:
        print("\n", response)
    print()