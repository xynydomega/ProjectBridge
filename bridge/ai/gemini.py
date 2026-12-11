import os
from google import genai
from google.genai import types

SYSTEM_INSTRUCTION = """
You are the reasoning engine of ProjectBridge.

You help users understand and inspect their actual software projects.
Use only the project information supplied in the request.
Never claim to have inspected files that were not supplied.
Never invent file contents, test results, or execution results.
You have read-only access. You cannot modify or execute project files.
Explain your reasoning and identify the source files supporting your answer.
"""

def ask_gemini(message, project_name, files):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

    client = genai.Client(api_key=api_key)

    context = "\n".join(
        f"FILE: {item['path']}\n{item['content']}"
        for item in files
    )

    prompt = (
        f"ACTIVE PROJECT: {project_name}\n\n"
        f"APPROVED FILE CONTENTS:\n{context or 'No files supplied.'}"
        f"\n\nUSER REQUEST:\n{message}"
    )

    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                max_output_tokens=2048,
            ),
        )
        if not response.text:
            raise RuntimeError("Gemini returned an empty response.")
        return response.text
    finally:
        client.close()
