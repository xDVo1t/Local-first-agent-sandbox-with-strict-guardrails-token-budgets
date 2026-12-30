import json
from openai import OpenAI
from src.schemas.tools import AgentDecision

class LocalLLMClient:
    def __init__(self, base_url: str = "http://127.0.0.1:9931/v1", model: str = "qwen2.5-coder"):
        self.client = OpenAI(base_url=base_url, api_key="local-no-key-required")
        self.model = model
        self.json_schema = AgentDecision.model_json_schema()

    def next_step(self, messages: list[dict]) -> tuple[AgentDecision, dict]:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.1,  # Low temperature for deterministic code & JSON adherence
            max_tokens=1500,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "agent_decision",
                    "strict": True,
                    "schema": self.json_schema,
                },
            },
        )

        raw_content = response.choices[0].message.content
        parsed_dict = json.loads(raw_content)
        decision = AgentDecision.model_validate(parsed_dict)

        usage = {
            "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
            "completion_tokens": response.usage.completion_tokens if response.usage else 0,
        }
        return decision, usage