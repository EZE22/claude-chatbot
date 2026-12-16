"""Generate and grade a candidate example meal plan for the prompt.

Runs the current prompt on an athlete who is not in meal_dataset.json,
grades the result, and saves the plan to example_output.txt. Using a
held-out athlete avoids data leakage: the example never contains the
answer to a test case.
"""

# Reuse the eval's functions; the __main__ guard in meal_eval.py stops the eval from running
from meal_eval import run_prompt, grade_by_model

# Held-out athlete (the lesson's sample), shaped like a test case so both functions accept it
example_case = {
    "scenario": "Athlete maintaining weight and improving power, lactose intolerant",
    "prompt_inputs": {
        "height": "180",
        "weight": "75",
        "goal": "Maintain weight and improve power",
        "restrictions": "Lactose intolerance",
    },
}

# Write a plan with the current prompt, then grade it
output = run_prompt(example_case["prompt_inputs"])
grade = grade_by_model(example_case, output)

# Show the score and reasoning so you can decide whether the plan is good enough
print(f'Score: {grade["score"]}')
print(f'Reasoning: {grade["reasoning"]}')

# Save the raw plan for review; edit it by hand if needed before using it as the example
with open("example_output.txt", "w", encoding="utf-8") as file:
    file.write(output)