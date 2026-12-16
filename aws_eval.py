import anthropic
import ast
import json
import re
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


def validate_json(text):
    """Check whether the output is valid JSON.

    Any extra text, such as an intro or notes, makes the parse fail,
    so this checks format and syntax together.

    Args:
        text: Claude's output.

    Returns:
        10 if the output parses as JSON, otherwise 0.
    """
    try:
        json.loads(text.strip())
        return 10
    except json.JSONDecodeError:
        return 0


def validate_python(text):
    """Check whether the output is valid Python syntax.

    Uses ast.parse, which reads the code without running it.

    Args:
        text: Claude's output.

    Returns:
        10 if the output parses as Python, otherwise 0.
    """
    try:
        ast.parse(text.strip())
        return 10
    except SyntaxError:
        return 0


def validate_regex(text):
    """Check whether the output compiles as a regex.

    Note: almost any plain text is a valid regex, so this catches broken
    syntax like unclosed brackets but not extra commentary.

    Args:
        text: Claude's output.

    Returns:
        10 if the output compiles as a regex, otherwise 0.
    """
    try:
        re.compile(text.strip())
        return 10
    except re.error:
        return 0


def grade_syntax(output, test_case):
    """Run the validator that matches the test case's expected format.

    Args:
        output: Claude's output.
        test_case: A dictionary with a "format" key: "json", "python", or "regex".

    Returns:
        The syntax score, 0 or 10.
    """
    # Each return exits right away, so only one validator runs
    if test_case["format"] == "json":
        return validate_json(output)
    if test_case["format"] == "python":
        return validate_python(output)
    # "regex" is the only format left
    return validate_regex(output)


def run_prompt(test_case):
    """Fill one test case into the prompt template and get Claude's output.

    This template is the prompt being evaluated. Change it here to test
    a new prompt version.

    Args:
        test_case: A dictionary with a "task" key from the dataset.

    Returns:
        Claude's reply text for that task.
    """
    # v2 prompt: format rules ask for raw code only (raised the average from 4.17 to 9.33)
    prompt = f"""
Please solve the following task:

{test_case["task"]}

* Respond only with Python, JSON, or a plain Regex
* Do not add any comments, commentary, or explanation
* Do not wrap the response in code fences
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
    """Run one test case, grade it two ways, and package the result.

    The model grader judges task following. The code grader judges
    format and syntax. The final score is the average of both.

    Args:
        test_case: A dictionary with "task" and "format" keys.

    Returns:
        A dictionary with the output, test case, final score, both
        grader scores, and the model grader's reasoning.
    """
    output = run_prompt(test_case)

    # Model grader: does the output address the task?
    model_grade = grade_by_model(test_case, output)
    model_score = model_grade["score"]

    # Code grader: is the output clean, valid code in the right format?
    syntax_score = grade_syntax(output, test_case)

    # Equal weight to content quality and technical correctness
    score = (model_score + syntax_score) / 2

    # Keep both scores so you can see which grader pulled the total down
    return {
        "output": output,
        "test_case": test_case,
        "score": score,
        "model_score": model_score,
        "syntax_score": syntax_score,
        "reasoning": model_grade["reasoning"],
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

# Print a short summary line per task; :<8 pads the format name so columns line up
for result in results:
    print(f'{result["test_case"]["format"]:<8} model: {result["model_score"]}  syntax: {result["syntax_score"]}  final: {result["score"]}')

# Save full details (outputs and reasoning) to a file instead of printing them
with open("aws_eval_results.json", "w", encoding="utf-8") as file:
    json.dump(results, file, indent=2, ensure_ascii=False)