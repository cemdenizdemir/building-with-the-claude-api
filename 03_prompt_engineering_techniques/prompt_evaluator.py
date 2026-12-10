"""PromptEvaluator: generates a test dataset, runs a prompt on it, and grades each output with Claude."""

import html
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

from claude_chat import add_assistant_message, add_user_message, chat


class PromptEvaluator:
    def __init__(self, max_concurrent_tasks=3):
        self.max_concurrent_tasks = max_concurrent_tasks

    def generate_dataset(self, task_description, prompt_inputs_spec, output_file, num_cases=3):
        """Asks Claude for test cases and saves them. Reuses the file if it already exists."""
        if Path(output_file).exists():
            with open(output_file, "r") as f:
                return json.load(f)

        inputs_spec = "\n".join(f'- "{key}": {desc}' for key, desc in prompt_inputs_spec.items())
        prompt = f"""
Generate test cases for evaluating a prompt.

The prompt's task: {task_description}

Each test case provides these inputs:
{inputs_spec}

Return a JSON array with {num_cases} objects. Each object looks like:
{{
  "scenario": "Short description of what this case tests",
  "prompt_inputs": {{ ...one value for each input above... }},
  "solution_criteria": ["1-4 short, checkable criteria a good answer must meet"]
}}

Make the cases varied and realistic.
"""
        messages = []
        add_user_message(messages, prompt)
        add_assistant_message(messages, "```json")
        dataset = json.loads(chat(messages, stop_sequences=["```"]))

        with open(output_file, "w") as f:
            json.dump(dataset, f, indent=2)
        return dataset

    def grade_output(self, test_case, output, extra_criteria):
        """Asks Claude to score one output from 1 to 10."""
        criteria = "\n".join(f"- {c}" for c in test_case["solution_criteria"])
        prompt = f"""
You are an expert evaluator. Grade this AI-generated output.

Inputs: {json.dumps(test_case["prompt_inputs"])}

Solution criteria:
{criteria}

Mandatory requirements (any missing one means a score of 3 or lower):
{extra_criteria}

Output to grade:
<output>
{output}
</output>

Respond with a JSON object with:
- "strengths": 1-3 key strengths
- "weaknesses": 1-3 key weaknesses
- "reasoning": a concise explanation
- "score": a number between 1-10
"""
        messages = []
        add_user_message(messages, prompt)
        add_assistant_message(messages, "```json")
        return json.loads(chat(messages, stop_sequences=["```"]))

    def run_test_case(self, test_case, run_prompt_function, extra_criteria):
        output = run_prompt_function(test_case["prompt_inputs"])
        grade = self.grade_output(test_case, output, extra_criteria)
        return {
            "test_case": test_case,
            "output": output,
            "score": grade["score"],
            "reasoning": grade["reasoning"],
        }

    def run_evaluation(self, run_prompt_function, dataset_file, extra_criteria=""):
        """Runs every test case in parallel, prints the average score, and writes output.json and output.html."""
        with open(dataset_file, "r") as f:
            dataset = json.load(f)

        with ThreadPoolExecutor(max_workers=self.max_concurrent_tasks) as pool:
            results = list(
                pool.map(lambda case: self.run_test_case(case, run_prompt_function, extra_criteria), dataset)
            )

        average_score = mean(result["score"] for result in results)
        print(f"Average score: {average_score:.1f} / 10")

        with open("output.json", "w") as f:
            json.dump(results, f, indent=2)
        with open("output.html", "w", encoding="utf-8") as f:
            f.write(self.build_report(results, average_score))
        print("Report written to output.html")

        return results

    def build_report(self, results, average_score):
        rows = ""
        for result in results:
            rows += f"""
<tr>
  <td>{html.escape(result["test_case"].get("scenario", ""))}</td>
  <td><pre>{html.escape(json.dumps(result["test_case"]["prompt_inputs"], indent=2))}</pre></td>
  <td><pre>{html.escape(result["output"])}</pre></td>
  <td class="score">{result["score"]}</td>
  <td>{html.escape(result["reasoning"])}</td>
</tr>"""
        return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Prompt Evaluation Report</title>
<style>
  body {{ font-family: sans-serif; margin: 24px; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th, td {{ border: 1px solid #ccc; padding: 8px; vertical-align: top; }}
  th {{ background: #f3f3f3; }}
  pre {{ white-space: pre-wrap; margin: 0; max-height: 400px; overflow: auto; }}
  .score {{ font-weight: bold; text-align: center; }}
</style></head>
<body>
<h1>Prompt Evaluation Report</h1>
<p>Average score: <b>{average_score:.1f} / 10</b> ({len(results)} cases)</p>
<table>
<tr><th>Scenario</th><th>Inputs</th><th>Output</th><th>Score</th><th>Reasoning</th></tr>
{rows}
</table>
</body></html>"""
