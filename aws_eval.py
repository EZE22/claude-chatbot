import anthropic
import json
from dotenv import load_dotenv

# Load ANTHROPIC_API_KEY from the .env file into the environment
load_dotenv()

# Client that talks to the Anthropic API (finds the API key on its own)
client = anthropic.Anthropic()

# Model used to answer each test case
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


def run_prompt(test_case):
    """Fill one test case into the prompt template and get Claude's output.

    This template is the prompt being evaluated. Change it here to test
    a new prompt version.

    Args:
        test_case: A dictionary with a "task" key from the dataset.

    Returns:
        Claude's reply text for that task.
    """
    # Plain v1 prompt with no format rules, so expect verbose output
    prompt = f"""
Please solve the following task:

{test_case["task"]}
"""
    output = chat(prompt)
    return output


def run_test_case(test_case):
    """Run one test case and package its output with a score.

    Args:
        test_case: A dictionary with a "task" key from the dataset.

    Returns:
        A dictionary with the output, the original test case, and the score.
    """
    output = run_prompt(test_case)

    # TODO: replace with real grading (placeholder lets the pipeline run end to end)
    score = 10

    # Keep the test case with its result so low scores can be traced back
    return {
        "output": output,
        "test_case": test_case,
        "score": score,
    }


def run_eval(dataset):
    """Run every test case in the dataset and collect the results.

    Args:
        dataset: A list of test case dictionaries.

    Returns:
        A list of result dictionaries, one per test case.
    """
    results = []

    # One Claude call per test case, run one after another
    for test_case in dataset:
        result = run_test_case(test_case)
        results.append(result)

    return results


# Load the fixed dataset saved by generate_dataset.py
with open("dataset.json", "r", encoding="utf-8") as file:
    dataset = json.load(file)

# Run the full eval
results = run_eval(dataset)

# Print every result as readable JSON; ensure_ascii=False keeps symbols readable
print(json.dumps(results, indent=2, ensure_ascii=False))