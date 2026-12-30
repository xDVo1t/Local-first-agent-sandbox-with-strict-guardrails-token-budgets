from dataclasses import dataclass

@dataclass
class BudgetTracker:
    max_steps: int = 8
    max_total_tokens: int = 16000
    max_consecutive_errors: int = 3

    steps_used: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    consecutive_errors: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def record_llm_usage(self, prompt_toks: int, completion_toks: int) -> None:
        self.steps_used += 1
        self.prompt_tokens += prompt_toks
        self.completion_tokens += completion_toks

    def check_can_continue(self) -> tuple[bool, str]:
        if self.steps_used >= self.max_steps:
            return False, f"Step ceiling reached ({self.steps_used}/{self.max_steps})."
        if self.total_tokens >= self.max_total_tokens:
            return False, f"Token ceiling reached ({self.total_tokens}/{self.max_total_tokens})."
        if self.consecutive_errors >= self.max_consecutive_errors:
            return False, f"Aborted after {self.consecutive_errors} consecutive tool/validation failures."
        return True, "OK"