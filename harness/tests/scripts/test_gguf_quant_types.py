"""Unit tests for creating reference GGUF tensor quantization rules.

Usage: Run with ``uv run pytest tests/scripts/test_gguf_quant_types.py``.
"""

from types import SimpleNamespace

from scripts.gguf_quant_types import quant_type_rules


def test_quant_type_rules_escape_tensor_names_and_skip_unquantized_types():
    tensors = [
        SimpleNamespace(name="layer.0/weight", tensor_type=SimpleNamespace(name="Q6_K")),
        SimpleNamespace(name="embed", tensor_type=SimpleNamespace(name="F16")),
        SimpleNamespace(name="layer.1", tensor_type=SimpleNamespace(name="Q4_K")),
    ]

    rules, counts = quant_type_rules(tensors)

    assert rules == [r"^layer\.0/weight$=q6_k", r"^layer\.1$=q4_k"]
    assert counts == {"Q6_K": 1, "Q4_K": 1}
