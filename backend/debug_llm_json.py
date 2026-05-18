#!/usr/bin/env python3
"""Debug LLM JSON output."""

import json
import os
import sys

# Set up environment
os.chdir(r"D:\Project\ChatBranch\backend")
os.environ["CHATBRANCH_ENV"] = "development"

from app.services.llm_provider import init_llm_provider
from app.prompts.snapshot_generator import build_snapshot_generator_prompt, get_snapshot_schema

# Test prompt
test_messages = [
    {"sender_name": "用户", "sender_role": "user", "content": "你好", "sent_at": "2024-01-01T10:00:00"},
    {"sender_name": "朋友", "sender_role": "friend", "content": "你好呀", "sent_at": "2024-01-01T10:01:00"},
]

prompt = build_snapshot_generator_prompt(
    messages=test_messages,
    timestamp_start="2024-01-01T10:00:00",
    timestamp_end="2024-01-01T10:01:00",
    friend_name="测试朋友",
)

schema = get_snapshot_schema()

print("=== Testing LLM JSON Completion ===")
print(f"Prompt length: {len(prompt)} chars")
print(f"Schema: {json.dumps(schema, indent=2, ensure_ascii=False)}")

try:
    llm = init_llm_provider()

    # Manually construct the request to get raw output
    import requests
    from app.core.config import settings

    schema_str = json.dumps(schema, indent=2, ensure_ascii=False)
    system_prompt = f"""You are a helpful assistant that outputs valid JSON.

Required JSON schema:
{schema_str}

Output ONLY valid JSON matching this schema. No markdown, no explanation."""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt},
    ]

    payload = {
        "model": settings.llm_model_json,
        "messages": messages,
        "max_tokens": settings.llm_max_tokens,
        "temperature": 0.5,
        "response_format": {"type": "json_object"},
    }

    print(f"\n=== Sending Request ===")
    print(f"Model: {settings.llm_model_json}")
    print(f"Base URL: {settings.llm_base_url}")

    response = requests.post(
        f"{settings.llm_base_url}/chat/completions",
        headers={
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=120,
    )

    print(f"\nStatus: {response.status_code}")
    data = response.json()
    raw_content = data["choices"][0]["message"].get("content", "")

    print(f"\n=== RAW LLM OUTPUT ===")
    print(raw_content)
    print(f"\n=== OUTPUT LENGTH: {len(raw_content)} ===")
    print(f"=== STARTS WITH: {repr(raw_content[:100])} ===")
    print(f"=== ENDS WITH: {repr(raw_content[-100:]) if len(raw_content) > 100 else repr(raw_content)} ===")

    # Try to parse it
    print(f"\n=== Trying json.loads ===")
    try:
        result = json.loads(raw_content)
        print(f"Success! Keys: {list(result.keys())}")
    except json.JSONDecodeError as e:
        print(f"JSON Error: {e}")

        # Try cleaning
        print(f"\n=== Trying to clean ===")
        cleaned = raw_content.strip()
        if cleaned.startswith("```"):
            first_nl = cleaned.find("\n")
            if first_nl != -1:
                cleaned = cleaned[first_nl:].strip()
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3].strip()

        print(f"Cleaned starts with: {repr(cleaned[:100])}")
        print(f"Cleaned ends with: {repr(cleaned[-100:])}")

        try:
            result = json.loads(cleaned)
            print(f"Success after cleaning! Keys: {list(result.keys())}")
        except json.JSONDecodeError as e2:
            print(f"Still failed: {e2}")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()

print("\nDone!")
