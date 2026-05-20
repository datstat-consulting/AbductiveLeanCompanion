# Adding a new strategy

Create a class with a `suggest(state)` method.

```python
from alc.strategies.base import ProofSuggestion

class MyStrategy:
    name = "domain.my_strategy"

    def suggest(self, state):
        if not my_trigger(state):
            return []
        return [ProofSuggestion(
            name=self.name,
            title="Human-readable proof bridge",
            lean_code="by\n  ...",
            explanation=("Why the bridge is plausible.",),
            prerequisites=("which local facts/imports are needed",),
            cost=1.0,
            confidence=0.8,
            tags=("domain",),
            generated_by=self.name,
        )]
```

Then register it in `AbductiveLeanCompanion.default()`.

Good strategies should answer:

```text
What goal shape triggers this?
What local hypotheses are required?
What is the missing mathematical bridge?
What Lean term/tactic should be tried?
What constraints would make the bridge invalid?
```
