import json
import os

from dotenv import load_dotenv
from langchain_openrouter import ChatOpenRouter

def parse_json_object(text: str) -> dict:
    text = text.strip()

    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1]).strip()

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        raise ValueError("invalid JSON")

    if not isinstance(parsed, dict):
        raise ValueError("expected a JSON object")

    return parsed

# if __name__ == "__main__":
#     print(parse_json_object('{"a": 1}'))
#     print(parse_json_object('```json\n{"a": 1}\n```'))

#     try:
#         parse_json_object("not json")
#     except ValueError as err:
#         print("caught:", err)


def get_llm() -> ChatOpenRouter:
    load_dotenv()

    api_key = os.getenv('OPENROUTER_API_KEY')
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY is missing")

    model = os.getenv('OPENROUTER_MODEL') or "openrouter/free"

    llm = ChatOpenRouter(
        model=model,
        api_key=api_key,
        temperature=0
    )

    return llm

def ask_json(prompt: str) -> dict:
    llm = get_llm()

    for _ in range(2):
        response = llm.invoke(prompt)
        try:
            return parse_json_object(response.content)
        except ValueError:
            pass

    raise ValueError("model did not return valid JSON after 2 attempts")