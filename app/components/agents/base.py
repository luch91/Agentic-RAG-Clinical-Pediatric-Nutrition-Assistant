from typing import Dict, Any


class Agent:
    """Base interface for agent scaffolding."""
    name: str = "base"

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError
