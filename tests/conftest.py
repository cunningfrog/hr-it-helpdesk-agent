import os

# Unit tests never call an LLM: the guard falls back to its keyword classifier.
os.environ.setdefault("GUARD_USE_LLM", "false")
