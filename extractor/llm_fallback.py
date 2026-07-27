"""Optional LLM-based extraction fallback for posts the regex parser can't cleanly parse.

Claude is used only as a per-post, inference-time text-extraction tool (turning one post's
text into the same structured JSON fields the regex parser produces) - no model training or
fine-tuning occurs, and no Reddit data is sent anywhere for training purposes.
"""
import json
import os

from .parser import FIELD_ALIASES

FIELDS = list(FIELD_ALIASES.keys())

PROMPT_TEMPLATE = """The following is a Reddit post from r/PTOrdenado, a Portuguese subreddit where users \
self-report their job's salary and conditions using a template. Extract the fields below from the post \
text. Respond with ONLY a JSON object mapping each field name to its extracted value (as a string, in \
Portuguese, exactly as written in the post) or null if the field is missing/not mentioned.

Fields: {fields}

Post text:
---
{post_text}
---

JSON:"""


def extract_with_llm(post_text: str) -> dict:
    import anthropic

    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    prompt = PROMPT_TEMPLATE.format(fields=", ".join(FIELDS), post_text=post_text)
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )
    text = response.content[0].text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.split("\n", 1)[1] if "\n" in text else text
    record = json.loads(text)
    return {field: record.get(field) for field in FIELDS}
