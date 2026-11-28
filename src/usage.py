"""Bound outbound attempts and bytes; account provider-reported usage honestly."""
from dataclasses import dataclass, field


class BudgetExceeded(ValueError):
    pass


# Published uncached token rates, not an account invoice or a free-tier guarantee.
PRICE_PER_MILLION = {'openai/gpt-oss-120b': (0.15, 0.60)}


@dataclass
class UsageBudget:
    max_calls: int = 6
    max_request_bytes: int = 32768
    max_total_bytes: int = 131072
    max_completion_tokens: int = 1024
    attempts: int = field(default=0, init=False)
    request_bytes: int = field(default=0, init=False)
    prompt_tokens: int = field(default=0, init=False)
    completion_tokens: int = field(default=0, init=False)
    reports: int = field(default=0, init=False)
    unknown: int = field(default=0, init=False)
    model_id: str | None = field(default=None, init=False)
    pending: bool = field(default=False, init=False)

    def __post_init__(self):
        for value, cap in ((self.max_calls, 6), (self.max_request_bytes, 32768),
                           (self.max_total_bytes, 131072), (self.max_completion_tokens, 1024)):
            if type(value) is not int or not 1 <= value <= cap:
                raise ValueError('invalid budget limit')

    def reserve(self, model_id, size):
        if self.pending or self.attempts >= self.max_calls or size > self.max_request_bytes or self.request_bytes+size > self.max_total_bytes:
            raise BudgetExceeded('provider request budget exhausted')
        if self.model_id is not None and self.model_id != model_id:
            raise BudgetExceeded('model changed inside budget session')
        self.model_id = model_id
        self.attempts += 1
        self.request_bytes += size
        self.pending = True

    def settle(self, usage):
        if not self.pending:
            raise RuntimeError('no pending reservation')
        self.pending = False
        p = usage.get('prompt_tokens') if isinstance(usage, dict) else None
        c = usage.get('completion_tokens') if isinstance(usage, dict) else None
        if type(p) is int and p >= 0 and type(c) is int and c >= 0:
            self.prompt_tokens += p
            self.completion_tokens += c
            self.reports += 1
        else:
            self.unknown += 1

    def snapshot(self):
        rates = PRICE_PER_MILLION.get(self.model_id)
        cost = round((self.prompt_tokens*rates[0]+self.completion_tokens*rates[1])/1e6, 9) if rates and self.reports else None
        return {'model_id':self.model_id,'attempts':self.attempts,'max_calls':self.max_calls,
                'request_bytes':self.request_bytes,'max_request_bytes':self.max_request_bytes,
                'max_total_bytes':self.max_total_bytes,'max_completion_tokens_per_call':self.max_completion_tokens,
                'completion_tokens_reserved':self.attempts*self.max_completion_tokens,
                'prompt_tokens_reported':self.prompt_tokens,'completion_tokens_reported':self.completion_tokens,
                'usage_reports':self.reports,'usage_unknown':self.unknown+int(self.pending),
                'estimate_usd_reported_usage':cost,'price_basis':'published uncached rates; not actual billing',
                'scope':'cumulative model session; unreported usage is unknown'}
