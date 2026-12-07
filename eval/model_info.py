"""Print the model/runtime details for the README and time one draft.

Usage: python -m eval.model_info
Reads LLM_BASE_URL / LLM_MODEL / LLM_API_KEY (or .env). For Ollama it also asks
/api/version and /api/show for the runtime version, parameter count and quantisation.
"""
import time

import requests

from pipeline.draft import draft_application
from pipeline.drafter_llm import LLMDrafter

SAMPLE = {"application_id": "TIMING-1",
          "experience": "I solder small kits and I have fixed a few old radios.",
          "project_idea": "A small amplifier for my guitar.", "availability_notes": "",
          "requested_areas": [{"area_id": "ELEC", "name": "Electronics bench"}],
          "allowed_tags": [], "rule_results": []}


def ollama_details(base_url, model):
    """Return (version, details dict) from an Ollama server, or (None, {}) if not Ollama."""
    root = base_url.rstrip("/").removesuffix("/v1")
    try:
        version = requests.get(f"{root}/api/version", timeout=5).json().get("version")
        details = requests.post(f"{root}/api/show", json={"model": model}, timeout=10).json()
        return version, details.get("details", {})
    except (requests.RequestException, ValueError):
        return None, {}


def main():
    """Print model info, then time one cold and one warm draft."""
    llm = LLMDrafter.from_env()
    version, details = ollama_details(llm.url.removesuffix("/chat/completions"), llm.model)
    print(f"model:          {llm.model}")
    print(f"endpoint:       {llm.url}")
    if version:
        print(f"runtime:        Ollama {version}")
        print(f"parameters:     {details.get('parameter_size')}")
        print(f"quantisation:   {details.get('quantization_level')}")
        print(f"family/format:  {details.get('family')} / {details.get('format')}")
    for label in ("first draft (includes model load)", "second draft (warm)"):
        started = time.perf_counter()
        draft, _ = draft_application(SAMPLE, [], {"areas": {}}, llm)
        print(f"{label}: {time.perf_counter() - started:.2f}s, drafted_by={draft['drafted_by']}")


if __name__ == "__main__":
    main()
