import anthropic
import json
from statistics import mean
from dotenv import load_dotenv

# Load ANTHROPIC_API_KEY from the .env file into the environment
load_dotenv()

# Client that talks to the Anthropic API (finds the API key on its own)
client = anthropic.Anthropic()

# Model used both to write meal plans and to grade them
model = "claude-haiku-5-5"

# The goal the grader judges against
task_description = "Write a compact, concise 1 day meal plan for a single athlete"

# What a good output must include; the grader scores against this checklist
extra_criteria = """
The output should include:
- Daily caloric total
- Macronutrient breakdown
- Meals with exact foods, portions, and timing
"""

# Gold-standard plan for a held-out athlete (not in meal_dataset.json, to avoid data leakage)
# Kept in its own file so it is easy to swap, and so braces in the text cannot break the f-string
with open("example_output.txt", "r", encoding="utf-8") as file:
    example_output = file.read()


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


def run_prompt(prompt_inputs):
    """Fill one athlete's inputs into the prompt template and get a meal plan.

    This template is the prompt being evaluated. Change it here to test
    a new prompt version. XML tags separate the athlete's data, the
    guidelines, and the one-shot example.

    Args:
        prompt_inputs: A dictionary with height, weight, goal, and restrictions.

    Returns:
        Claude's meal plan text, or None if no text came back.
    """
    # Version history (each averaged over 3 runs):
    # v1 question prompt: 5.67, 0% pass
    # v2 clear and direct first line: about 6.67, 33 to 67% pass
    # v3 specific guidelines: about 7.78, 100% pass
    # v4 XML tags: about 7.78, 100% pass (no change, kept for readability)
    # v5 one-shot example: about 7.89, 100% pass; more consistent format,
    #    but plans copy the example's meal times and dinner pattern
    prompt = f"""
Generate a one-day meal plan for an athlete that meets their dietary restrictions.

<athlete_information>
- Height: {prompt_inputs["height"]}
- Weight: {prompt_inputs["weight"]}
- Goal: {prompt_inputs["goal"]}
- Dietary restrictions: {prompt_inputs["restrictions"]}
</athlete_information>

<guidelines>
1. Include an accurate daily calorie amount
2. Show protein, fat, and carb amounts
3. Specify when to eat each meal
4. Use only foods that fit the restrictions
5. List all portion sizes in grams
6. Keep it budget-friendly if mentioned
7. Make sure the meal totals add up to the daily calorie and macro totals
8. Keep it compact: output only the meal plan, with no extra sections such as tips, supplements, or race-day advice
</guidelines>

Here is an example input with an ideal response:

<example>
<sample_input>
- Height: 180
- Weight: 75
- Goal: Maintain weight and improve power
- Dietary restrictions: Lactose intolerance
</sample_input>
<ideal_output>
{example_output}
</ideal_output>
</example>

This example is ideal because it is compact, gives exact foods, portions in grams, and meal times, and its meal totals match the daily calorie and macro totals. Match its format and level of detail, but choose foods that fit the athlete above.
"""
    # 16000 tokens because guideline 7's arithmetic makes Claude think much longer
    return chat(prompt, max_tokens=16000)


def grade_by_model(test_case, output, attempts=3):
    """Use Claude as a judge to grade one meal plan, retrying on bad replies.

    The judge sees the task, the athlete's inputs, the output, and the
    extra criteria, and explains its assessment before scoring. If the
    reply is not valid JSON or is missing keys, it asks again.

    Args:
        test_case: A dictionary with "scenario" and "prompt_inputs" keys.
        output: The meal plan Claude wrote for that athlete.
        attempts: How many times to try before giving up.

    Returns:
        A dictionary with "strengths", "weaknesses", "reasoning", and "score".

    Raises:
        ValueError: If every attempt returns unusable JSON.
    """
    # json.dumps turns the inputs dictionary into text for the prompt
    eval_prompt = f"""
You are an expert evaluator. Grade this AI-generated output.

Task: {task_description}

Inputs: {json.dumps(test_case["prompt_inputs"])}

Output: {output}

Grading criteria:
{extra_criteria}

Provide your evaluation as a JSON object with:
- "strengths": An array of 1-3 key strengths
- "weaknesses": An array of 1-3 key areas for improvement
- "reasoning": A concise explanation of your assessment
- "score": A number between 1-10

Respond with only the JSON object. Do not use code fences or add any other text.
Do not use double quotes inside your text values. Use single quotes instead.
"""
    # range(3) gives 0, 1, 2, so this tries up to three times
    for attempt in range(attempts):
        # Extra room so the judge's thinking does not cut off the JSON
        eval_text = chat(eval_prompt, max_tokens=8000)

        try:
            grade = parse_json(eval_text)
            # Only accept a reply that has the keys the pipeline needs
            if "score" in grade and "reasoning" in grade:
                return grade
        # Broken JSON, or a None reply (None has no .strip), falls through to retry
        except (json.JSONDecodeError, AttributeError):
            pass

        # attempt + 1 shows 1, 2, 3 instead of 0, 1, 2
        print(f"[Grader reply unusable, retrying ({attempt + 1}/{attempts})]")

    # Only reached if every attempt failed
    raise ValueError("Grader failed to return valid JSON after all retries")


def run_test_case(test_case):
    """Run one athlete through the prompt, grade the plan, and package the result.

    If the prompt returns no text, the result is scored 0 without calling
    the grader, so a pipeline failure is never mistaken for a bad plan.

    Args:
        test_case: A dictionary with "scenario" and "prompt_inputs" keys.

    Returns:
        A dictionary with the scenario, output, score, and reasoning.
    """
    output = run_prompt(test_case["prompt_inputs"])

    # No text means thinking used the whole token budget; skip the grader
    if output is None:
        return {
            "scenario": test_case["scenario"],
            "output": None,
            "score": 0,
            "reasoning": "No text returned. The model hit max_tokens before writing a plan.",
        }

    grade = grade_by_model(test_case, output)

    # Keep the scenario so each result is easy to identify
    return {
        "scenario": test_case["scenario"],
        "output": output,
        "score": grade["score"],
        "reasoning": grade["reasoning"],
    }


def run_eval(dataset):
    """Run every test case and print the average score and pass rate.

    Args:
        dataset: A list of test case dictionaries.

    Returns:
        A list of result dictionaries, one per test case.
    """
    results = []

    # One plan call and one grading call per athlete, run in order
    for test_case in dataset:
        result = run_test_case(test_case)
        results.append(result)

    # Pull the scores out once so both metrics can use them
    scores = [result["score"] for result in results]

    # Average: one number to compare prompt versions
    average_score = mean(scores)

    # Pass rate: share of test cases scoring 7 or higher, shown as a percent
    pass_rate = sum(1 for score in scores if score >= 7) / len(scores) * 100

    print(f"Average score: {average_score:.2f}")
    print(f"Pass rate (7+): {pass_rate:.0f}%")

    return results


# Runs only when this file is run directly, not when another file imports it
# (make_example.py imports run_prompt and grade_by_model without triggering the eval)
if __name__ == "__main__":
    # Load the fixed dataset saved by generate_meal_dataset.py
    with open("meal_dataset.json", "r", encoding="utf-8") as file:
        dataset = json.load(file)

    # Run the full eval
    results = run_eval(dataset)

    # One short line per athlete; [:70] trims the scenario so lines stay readable
    for result in results:
        print(f'{result["score"]:<3} {result["scenario"][:70]}')

    # Save full details (plans and reasoning) to a file instead of printing them
    with open("meal_eval_results.json", "w", encoding="utf-8") as file:
        json.dump(results, file, indent=2, ensure_ascii=False)