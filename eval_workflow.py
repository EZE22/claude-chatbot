import anthropic
import json
import os
from datetime import datetime
from dotenv import load_dotenv

# Load ANTHROPIC_API_KEY from the .env file into the environment
load_dotenv()

# Client that talks to the Anthropic API (finds the API key on its own)
client = anthropic.Anthropic()

# Model used for both answering and grading
model = "claude-haiku-5-5"

# Label saved with each run; change it whenever you edit build_prompt()
#prompt_version = "v1: basic prompt" remove ample detail in the build prompt to make it basic
prompt_version = "v2: ample detail"


def chat(prompt):
    """Send a single prompt to Claude and return the reply text.

    Each call is independent, with no conversation history, so every
    test question is answered on its own.

    Args:
        prompt: The full prompt text to send.

    Returns:
        The text of Claude's reply, or None if no text block came back.
    """
    response = client.messages.create(
        model=model,
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}],
    )

    # Content can include thinking blocks, so return only the text block
    for block in response.content:
        if block.type == "text":
            return block.text


def grader(question, answer):
    """Use Claude as a judge to score an answer from 1 to 10.

    This is model-based grading: a second Claude call reviews the
    question and answer and returns a score.

    Args:
        question: The original question from the dataset.
        answer: Claude's answer to that question.

    Returns:
        The score as an integer from 1 to 10.
    """
    # Instructions for the judge, with the question and answer filled in
    grader_prompt = f"""
You are grading an AI assistant's answer.

Question: {question}

Answer: {answer}

Score the answer from 1 to 10, where 10 is a perfect answer.
Respond with only the number, nothing else.
"""
    score_text = chat(grader_prompt)

    # strip() removes extra whitespace; int() turns "9" into the number 9
    return int(score_text.strip())


def build_prompt(question):
    """Fill one dataset question into the prompt template being tested.

    This template is what the eval measures. Change it, update
    prompt_version, and rerun to compare scores.

    Args:
        question: One question from the dataset.

    Returns:
        The complete prompt text.
    """
    prompt = f"""
Please answer the user's question:

{question}

Answer the question with ample detail 
"""
    return prompt


# Eval dataset: sample inputs the prompt should handle well
dataset = [
    "what's 2+2",
    "How do I make oatmeal?",
    "How far away is the Moon?",
]

# Collects one dictionary per question: question, answer, and score
results = []

# For each question: build the prompt, get an answer, grade it, save it
for question in dataset:
    answer = chat(build_prompt(question))
    score = grader(question, answer)
    results.append({"question": question, "answer": answer, "score": score})

# Print each result so you can read the answers next to their scores
for result in results:
    print("Q:", result["question"])
    print("A:", result["answer"], "\n")
    print("Score:", result["score"], "\n")

# One number for the whole prompt: total of all scores divided by the count
average = sum(result["score"] for result in results) / len(results)
print(f"Average score: {average:.2f}")

# File that keeps every run, so prompt versions can be compared over time
file_name = "eval_results.json"

# Load past runs if the file exists; otherwise start a new list
if os.path.exists(file_name):
    with open(file_name, "r", encoding="utf-8") as file:
        runs = json.load(file)
else:
    runs = []

# Add this run with when it ran, which prompt it used, and how it scored
runs.append({
    "timestamp": datetime.now().isoformat(timespec="seconds"),
    "prompt_version": prompt_version,
    "average": round(average, 2),
    "results": results,
})

# Rewrite the file with all runs; utf-8 and ensure_ascii=False keep symbols like ½ readable
with open(file_name, "w", encoding="utf-8") as file:
    json.dump(runs, file, indent=2, ensure_ascii=False)