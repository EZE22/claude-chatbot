import anthropic
import json
from statistics import mean
from dotenv import load_dotenv

# Load ANTHROPIC_API_KEY from the .env file into the environment
load_dotenv()

# Client that talks to the Anthropic API (finds the API key on its own)
client = anthropic.Anthropic()

# Model used both to answer test cases and to grade them
model = "claude-haiku-5-5"


def chat(prompt, max_tokens=1000):
    """Send a single prompt to Claude and return the reply text.

    Prints a warning when the reply hits max_tokens, so truncated
    replies are visible instead of failing silently.

    Args:
        prompt: The full prompt text to send.
        max_tokens: The most tokens Claude may use, including thinking.

    Returns:
        The text of Claude's reply, or None if no text block came back.
    """
    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )

    # max_tokens means the reply was cut off and may be incomplete
    if response.stop_reason == "max_tokens":
        print("[Warning: reply was cut off by max_tokens]")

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
        The parsed Python data, such as a dictionary or list.
    """
    # Remove spaces and newlines at both ends
    text = text.strip()

    # Safety net: only runs if the reply is wrapped in a code fence
    if text.startswith("```"):
        # Keep everything after the first line, dropping the ```json line
        text = text.split("\n", 1)[1]
        # Keep everything before the last ```, dropping the closing fence
        text = text.rsplit("```", 1)[0]

    # Turn the JSON string into Python data
    return json.loads(text)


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


def grade_by_model(test_case, output):
    """Use Claude as a code reviewer to grade one output.

    Asks for strengths, weaknesses, and reasoning before the score,
    which leads to more thoughtful scores than asking for a number alone.

    Args:
        test_case: A dictionary with a "task" key from the dataset.
        output: Claude's reply to that task.

    Returns:
        A dictionary with "strengths", "weaknesses", "reasoning", and "score".
    """
    # Reviewer instructions with the task and solution filled in
    eval_prompt = f"""
You are an expert code reviewer. Evaluate this AI-generated solution.

Task: {test_case["task"]}

Solution: {output}

Provide your evaluation as a JSON object with:
- "strengths": An array of 1-3 key strengths
- "weaknesses": An array of 1-3 key areas for improvement
- "reasoning": A concise explanation of your assessment
- "score": A number between 1-10

Respond with only the JSON object. Do not use code fences or add any other text.
"""
    # Extra room so the judge's thinking does not cut off the JSON
    eval_text = chat(eval_prompt, max_tokens=4000)
    return parse_json(eval_text)


def run_test_case(test_case):
    """Run one test case, grade the output, and package the result.

    Args:
        test_case: A dictionary with a "task" key from the dataset.

    Returns:
        A dictionary with the output, test case, score, and reasoning.
    """
    output = run_prompt(test_case)

    # Grade the output and keep both the number and the explanation
    model_grade = grade_by_model(test_case, output)
    score = model_grade["score"]
    reasoning = model_grade["reasoning"]

    # Keep the test case and reasoning so low scores can be traced and explained
    return {
        "output": output,
        "test_case": test_case,
        "score": score,
        "reasoning": reasoning,
    }


def run_eval(dataset):
    """Run every test case, collect the results, and print the average score.

    Args:
        dataset: A list of test case dictionaries.

    Returns:
        A list of result dictionaries, one per test case.
    """
    results = []

    # One answer call and one grading call per test case, run in order
    for test_case in dataset:
        result = run_test_case(test_case)
        results.append(result)

    # One number for the whole prompt, used to compare prompt versions
    average_score = mean([result["score"] for result in results])
    print(f"Average score: {average_score:.2f}")

    return results


# Load the fixed dataset saved by generate_dataset.py
with open("dataset.json", "r", encoding="utf-8") as file:
    dataset = json.load(file)

# Run the full eval
results = run_eval(dataset)

# Print every result as readable JSON; ensure_ascii=False keeps symbols readable
print(json.dumps(results, indent=2, ensure_ascii=False))