"""
Common Agent Interface for the APIIC Integrated Decision Support Framework.
Proves "define a method once and reuse it across services, changing only the service-specific inputs."
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseAgent(ABC):
    agent_id: str = "base_agent"
    name: str = "Base APIIC Agent"
    pillars: list[str] = []

    @abstractmethod
    def validate(self, data: dict[str, Any]) -> dict[str, Any]:
        """Step 2: Check completeness, consistency, unusual values and return a Data Quality Report."""

    @abstractmethod
    def select_models(self, request: dict[str, Any]) -> list[str]:
        """Step 3: Map request to pillar(s) and return ordered model chain."""

    @abstractmethod
    def run(self, chain: list[str], params: dict[str, Any]) -> dict[str, Any]:
        """Step 4: Execute deterministic models in sequence and return structured results."""

    @abstractmethod
    def explain(self, results: dict[str, Any]) -> str:
        """Step 5: Generate plain-language explanation and basis for recommendations."""
