"""Lesson: prompt engineering techniques — improve a prompt step by step and measure each change with an eval."""

from claude_chat import add_user_message, chat
from prompt_evaluator import PromptEvaluator


def run_prompt(prompt_inputs):
    prompt = f"""
Generate a one-day meal plan for an athlete that meets their dietary restrictions.

<athlete_information>
- Height: {prompt_inputs["height"]}
- Weight: {prompt_inputs["weight"]}
- Goal: {prompt_inputs["goal"]}
- Dietary restrictions: {prompt_inputs["restrictions"]}
</athlete_information>

Guidelines:
1. Include accurate daily calorie amount
2. Show protein, fat, and carb amounts
3. Specify when to eat each meal
4. Use only foods that fit restrictions
5. List all portion sizes in grams
6. Keep budget-friendly if mentioned

Here is an example input with an ideal output:

<sample_input>
- Height: 170
- Weight: 70
- Goal: Lose fat, keep muscle
- Dietary restrictions: Vegetarian
</sample_input>

<ideal_output>
Daily total: 2,200 kcal | Protein 130 g | Carbs 260 g | Fat 70 g

07:00 Breakfast
- Rolled oats 80 g, soy milk 250 g, banana 120 g, peanut butter 20 g

10:30 Snack
- Greek yogurt 200 g, almonds 20 g

13:00 Lunch
- Cooked lentils 250 g, cooked brown rice 180 g, spinach 80 g, olive oil 10 g

16:30 Pre-workout
- Apple 150 g, boiled eggs 100 g

20:00 Dinner
- Tofu 200 g, cooked quinoa 150 g, broccoli 200 g, olive oil 10 g
</ideal_output>

This example is ideal because it gives the calorie total and macros, exact foods
with portions in grams, a time for every meal, and only foods that fit the
vegetarian restriction.
"""

    messages = []
    add_user_message(messages, prompt)
    return chat(messages)


evaluator = PromptEvaluator(max_concurrent_tasks=5)

dataset = evaluator.generate_dataset(
    task_description="Write a compact, concise 1 day meal plan for a single athlete",
    prompt_inputs_spec={
        "height": "Athlete's height in cm",
        "weight": "Athlete's weight in kg",
        "goal": "Goal of the athlete",
        "restrictions": "Dietary restrictions of the athlete",
    },
    output_file="dataset.json",
    num_cases=3,
)

results = evaluator.run_evaluation(
    run_prompt_function=run_prompt,
    dataset_file="dataset.json",
    extra_criteria="""
The output should include:
- Daily caloric total
- Macronutrient breakdown
- Meals with exact foods, portions, and timing
""",
)
