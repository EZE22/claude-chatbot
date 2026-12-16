import anthropic
import json
from dotenv import load_dotenv

# Load ANTHROPIC_API_KEY from the .env file into the environment
load_dotenv()

# Client that talks to the Anthropic API (finds the API key on its own)
client = anthropic.Anthropic()

# A fast, low-cost model is a good fit for generating test data
model = "claude-haiku-5-5"


def chat(prompt):
    """Send a single prompt to Claude and return the reply text.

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


def parse_json(text):
    """Convert Claude's JSON reply into Python data.

    Strips extra whitespace and removes Markdown code fences if Claude
    added them, so the parse does not fail on formatting.

    Args:
        text: The raw reply text from Claude.

    Returns:
        The parsed Python data, usually a list of dictionaries.
    """
    # Remove spaces and newlines at both ends
    text = text.strip()

    # Safety net: only runs if the reply is wrapped in a code fence
    if text.startswith("```"):
        # Keep everything after the first line, dropping the ```json line
        text = text.split("\n", 1)[1]
        # Keep everything before the last ```, dropping the closing fence
        text = text.rsplit("```", 1)[0]

    # Turn the JSON string into a Python list
    return json.loads(text)


def generate_dataset():
    """Ask Claude to generate test tasks for the AWS code prompt.

    Each task needs Python, JSON, or a regex to solve, and includes a
    "format" field so the code grader knows which validator to run.

    Returns:
        A list of dictionaries, each with "task" and "format" keys.
    """
    # Regular string, not an f-string, since nothing is filled in
    prompt = """
Generate an evaluation dataset for a prompt evaluation. The dataset will be used to evaluate prompts that generate Python, JSON, or Regex specifically for AWS-related tasks. Generate an array of JSON objects, each representing a task that requires Python, JSON, or a Regex to complete.

Example output:
[
  {
    "task": "Description of task",
    "format": "python"
  }
]

* Focus on tasks that can be solved by writing a single Python function, a single JSON object, or a single regex
* Focus on tasks that do not require writing much code
* The "format" value must be exactly one of: "python", "json", or "regex"

Please generate 3 objects.
Respond with only the JSON array. Do not use code fences or add any other text.
"""
    text = chat(prompt)
    return parse_json(text)


# Generate the dataset once; rerun this file only when you want new tasks
dataset = generate_dataset()

# Overwrite dataset.json so the eval always loads one fixed set of tasks
with open("dataset.json", "w", encoding="utf-8") as file:
    json.dump(dataset, file, indent=2, ensure_ascii=False)

# Confirm how many tasks were saved
print(f"Saved {len(dataset)} tasks to dataset.json")