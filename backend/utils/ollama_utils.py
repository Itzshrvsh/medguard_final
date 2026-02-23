"""
Ollama model auto-detection utility.
Automatically detects and selects the best available Ollama model.
"""

import requests
from typing import Optional, List, Dict, Any


def get_available_models() -> List[str]:
    """
    Query Ollama API to get list of available models.
    
    Returns:
        List of available model names (e.g., ['deepseek-r1:1.5b', 'llama2:latest'])
    """
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        response.raise_for_status()
        data = response.json()
        models = data.get("models", [])
        return [model.get("name", "") for model in models if model.get("name")]
    except Exception as e:
        print(f"⚠ Warning: Could not fetch Ollama models: {e}")
        return []


def select_best_model(available_models: List[str], preferred_models: Optional[List[str]] = None) -> Optional[str]:
    """
    Select the best available model based on preferences.
    
    Args:
        available_models: List of available model names
        preferred_models: Optional list of preferred models in priority order
    
    Returns:
        Best available model name, or None if no models available
    """
    if not available_models:
        return None
    
    # Default preferences: prioritize medical/reasoning models, then general purpose
    if preferred_models is None:
        preferred_models = [
            "deepseek-r1:1.5b",      # Fast reasoning model
            "deepseek-r1:latest",
            "llama3:latest",         # General purpose
            "llama2:latest",
            "mistral:latest",
            "qwen:latest"
        ]
    
    # Try preferred models first
    for preferred in preferred_models:
        if preferred in available_models:
            return preferred
    
    # Fall back to first available model
    return available_models[0]


def get_ollama_model() -> str:
    """
    Get the Ollama model to use for this session.
    
    Returns:
        Model name to use
    
    Raises:
        RuntimeError: If no Ollama models are available
    """
    available = get_available_models()
    
    if not available:
        raise RuntimeError(
            "No Ollama models available. "
            "Please install at least one model using: ollama pull <model-name>"
        )
    
    selected = select_best_model(available)
    print(f"🤖 Using Ollama model: {selected}")
    print(f"   (Available models: {', '.join(available)})")
    
    return selected


# Cache the selected model to avoid repeated API calls
_CACHED_MODEL: Optional[str] = None


def get_model() -> str:
    """
    Get the cached Ollama model, or detect and cache it.
    
    Returns:
        Model name to use
    """
    global _CACHED_MODEL
    
    if _CACHED_MODEL is None:
        _CACHED_MODEL = get_ollama_model()
    
    return _CACHED_MODEL


def refresh_model_cache():
    """
    Force refresh of the model cache.
    Useful if models are added/removed during runtime.
    """
    global _CACHED_MODEL
    _CACHED_MODEL = None
    return get_model()


if __name__ == "__main__":
    # Test the model detection
    try:
        model = get_model()
        print(f"\n✓ Selected model: {model}")
    except RuntimeError as e:
        print(f"\n❌ Error: {e}")
