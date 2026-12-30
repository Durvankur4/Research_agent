import json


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