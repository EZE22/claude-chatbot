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
        # More room than the AWS generator, since these test cases are longer
        max_tokens=2000,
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
    """Ask Claude to generate athlete test cases for the meal plan prompt.

    Each test case has a short scenario and a prompt_inputs dictionary
    with the four values the prompt needs.

    Returns:
        A list of dictionaries, each with "scenario" and "prompt_inputs" keys.
    """
    # Regular string, not an f-string, since nothing is filled in
    prompt = """
Generate an evaluation dataset for a prompt that writes a compact, concise 1 day meal plan for a single athlete.

Each test case needs these inputs:
- height: Athlete's height in cm
- weight: Athlete's weight in kg
- goal: Goal of the athlete
- restrictions: Dietary restrictions of the athlete

Example output:
[
  {
    "scenario": "Short description of the athlete",
    "prompt_inputs": {
      "height": "180",
      "weight": "75",
      "goal": "Maintain weight and improve power",
      "restrictions": "Lactose intolerance"
    }
  }
]

* Make each test case a different kind of athlete with a different goal
* Use "None" when an athlete has no dietary restrictions

Please generate 3 objects.
Respond with only the JSON array. Do not use code fences or add any other text.
"""
    text = chat(prompt)
    return parse_json(text)


# Generate the dataset once; rerun this file only when you want new test cases
dataset = generate_dataset()

# Overwrite meal_dataset.json so the eval always loads one fixed set of athletes
with open("meal_dataset.json", "w", encoding="utf-8") as file:
    json.dump(dataset, file, indent=2, ensure_ascii=False)

# Confirm how many test cases were saved
print(f"Saved {len(dataset)} test cases to meal_dataset.json")