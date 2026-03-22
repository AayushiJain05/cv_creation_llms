"""
llm_engine.py - LLM Integration Module
========================================
Provides a unified interface to interact with LLMs via Ollama + LangChain.
Supports Gemma 3 1B (default), Llama 2, and other Ollama-hosted models.
"""

import json
import re
from langchain_ollama import OllamaLLM
from langchain_core.prompts import PromptTemplate

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import (
    OLLAMA_BASE_URL,
    DEFAULT_MODEL,
    TEMPERATURE,
    MAX_TOKENS,
)


class LLMEngine:
    """Wrapper around Ollama LLM via LangChain for CV-related operations."""

    def __init__(self, model_name: str = None, temperature: float = None):
        self.model_name = model_name or DEFAULT_MODEL
        self.temperature = temperature if temperature is not None else TEMPERATURE
        self._llm = None

    # ── lazy-init so we can change model on the fly ──────────────────
    @property
    def llm(self) -> OllamaLLM:
        if self._llm is None:
            self._llm = OllamaLLM(
                model=self.model_name,
                base_url=OLLAMA_BASE_URL,
                temperature=self.temperature,
                num_predict=MAX_TOKENS,
            )
        return self._llm

    def switch_model(self, model_name: str):
        """Switch to a different Ollama model at runtime."""
        self.model_name = model_name
        self._llm = None          # force re-creation

    # ── core call ────────────────────────────────────────────────────
    def invoke(self, prompt_template: str, variables: dict) -> str:
        """Run a prompt through the LLM and return raw text."""
        prompt = PromptTemplate(
            input_variables=list(variables.keys()),
            template=prompt_template,
        )
        chain = prompt | self.llm
        return chain.invoke(variables)

    def invoke_json(self, prompt_template: str, variables: dict) -> dict:
        """Run a prompt expecting a JSON response; parse and return dict."""
        raw = self.invoke(prompt_template, variables)
        return self._parse_json(raw)

    # ── helpers ──────────────────────────────────────────────────────
    @staticmethod
    def _parse_json(text: str) -> dict:
        """Best-effort extraction of JSON from LLM output."""
        # Try direct parse first
        text = text.strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Strip markdown code fences if present
        cleaned = re.sub(r"^```(?:json)?\s*", "", text, flags=re.MULTILINE)
        cleaned = re.sub(r"\s*```$", "", cleaned, flags=re.MULTILINE).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass

        # Try to find the first JSON object {...}
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

        # Last resort — return raw text in a wrapper dict
        return {"raw_response": text, "_parse_error": True}

    def health_check(self) -> bool:
        """Check if the Ollama server is reachable and the model is available."""
        try:
            import requests
            resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
            if resp.status_code == 200:
                models = [m["name"] for m in resp.json().get("models", [])]
                # Check exact name or name without tag
                model_base = self.model_name.split(":")[0]
                return any(
                    self.model_name in m or model_base in m for m in models
                )
            return False
        except Exception:
            return False

    def list_available_models(self) -> list:
        """Return a list of models available on the Ollama server."""
        try:
            import requests
            resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
            if resp.status_code == 200:
                return [m["name"] for m in resp.json().get("models", [])]
        except Exception:
            pass
        return []
