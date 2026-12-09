"""Unit tests for scripts/merge_lora.py (the shard-by-shard LoRA merge), on a
tiny synthetic base model and adapter of a few small tensors (no real model).

Usage:
    uv run --extra training pytest tests/scripts/test_merge_lora.py
"""

import json
import sys

import merge_lora
import pytest

# The default suite runs without the optional training dependencies.
torch = pytest.importorskip("torch")
tensor_io = pytest.importorskip("safetensors.torch")
load_file, save_file = tensor_io.load_file, tensor_io.save_file

SHARD1 = "model-00001-of-00002.safetensors"
SHARD2 = "model-00002-of-00002.safetensors"
TARGET = "model.layers.0.q_proj.weight"


def make_base(root, dtype=torch.float32):
    """A two-shard base model: q_proj (adapted) and k_proj in shard 1, norm in shard 2."""
    root.mkdir()
    torch.manual_seed(0)
    tensors = {
        TARGET: torch.randn(3, 4).to(dtype),
        "model.layers.0.k_proj.weight": torch.randn(3, 4).to(dtype),
        "model.norm.weight": torch.ones(4, dtype=dtype),
    }
    save_file({k: tensors[k] for k in (TARGET, "model.layers.0.k_proj.weight")}, root / SHARD1)
    save_file({"model.norm.weight": tensors["model.norm.weight"]}, root / SHARD2)
    weight_map = {TARGET: SHARD1, "model.layers.0.k_proj.weight": SHARD1}
    weight_map["model.norm.weight"] = SHARD2
    (root / "model.safetensors.index.json").write_text(json.dumps({"weight_map": weight_map}))
    (root / "config.json").write_text("{}")
    (root / "tokenizer.json").write_text("{}")
    (root / "vocab.txt").write_text("a\n")
    (root / "README.md").write_text("not copied")
    return tensors


def make_adapter(root, config=None, tensors=None):
    """A rank-2 adapter on q_proj with lora_alpha 4 (scale 2)."""
    root.mkdir()
    a, b = torch.randn(2, 4), torch.randn(3, 2)
    prefix = "base_model.model.model.layers.0.q_proj"
    if tensors is None:
        tensors = {f"{prefix}.lora_A.weight": a, f"{prefix}.lora_B.weight": b}
    save_file(tensors, root / "adapter_model.safetensors")
    (root / "adapter_config.json").write_text(json.dumps(config or {"lora_alpha": 4, "r": 2}))
    return a, b


def run(monkeypatch, base, adapter, out, *extra):
    """Run merge_lora.main with the given command-line arguments."""
    monkeypatch.setattr(sys, "argv", ["merge_lora.py", str(base), str(adapter), str(out), *extra])
    merge_lora.main()


def test_targeted_weight_gets_the_scaled_lora_update(monkeypatch, tmp_path):
    base = make_base(tmp_path / "base")
    a, b = make_adapter(tmp_path / "adapter")
    run(monkeypatch, tmp_path / "base", tmp_path / "adapter", tmp_path / "out")
    merged = load_file(tmp_path / "out" / SHARD1)[TARGET]
    assert torch.allclose(merged, base[TARGET] + 2.0 * (b @ a), atol=1e-6)


def test_weights_without_an_adapter_are_unchanged(monkeypatch, tmp_path):
    base = make_base(tmp_path / "base")
    make_adapter(tmp_path / "adapter")
    run(monkeypatch, tmp_path / "base", tmp_path / "adapter", tmp_path / "out")
    shard1, shard2 = load_file(tmp_path / "out" / SHARD1), load_file(tmp_path / "out" / SHARD2)
    assert torch.equal(shard1["model.layers.0.k_proj.weight"], base["model.layers.0.k_proj.weight"])
    assert torch.equal(shard2["model.norm.weight"], base["model.norm.weight"])


def test_merged_weight_keeps_the_base_type_by_default(monkeypatch, tmp_path):
    make_base(tmp_path / "base", dtype=torch.bfloat16)
    make_adapter(tmp_path / "adapter")
    run(monkeypatch, tmp_path / "base", tmp_path / "adapter", tmp_path / "out")
    assert load_file(tmp_path / "out" / SHARD1)[TARGET].dtype == torch.bfloat16


def test_float16_option_changes_only_the_merged_weights(monkeypatch, tmp_path):
    make_base(tmp_path / "base", dtype=torch.bfloat16)
    make_adapter(tmp_path / "adapter")
    run(
        monkeypatch, tmp_path / "base", tmp_path / "adapter", tmp_path / "out", "--dtype", "float16"
    )
    shard1 = load_file(tmp_path / "out" / SHARD1)
    assert shard1[TARGET].dtype == torch.float16
    assert shard1["model.layers.0.k_proj.weight"].dtype == torch.bfloat16


def test_copies_index_config_and_tokenizer_files_only(monkeypatch, tmp_path):
    make_base(tmp_path / "base")
    make_adapter(tmp_path / "adapter")
    run(monkeypatch, tmp_path / "base", tmp_path / "adapter", tmp_path / "out")
    names = {p.name for p in (tmp_path / "out").iterdir()}
    assert names == {
        SHARD1,
        SHARD2,
        "model.safetensors.index.json",
        "config.json",
        "tokenizer.json",
        "vocab.txt",
    }


def test_prints_each_shard_and_the_merge_summary(monkeypatch, capsys, tmp_path):
    make_base(tmp_path / "base")
    make_adapter(tmp_path / "adapter")
    run(monkeypatch, tmp_path / "base", tmp_path / "adapter", tmp_path / "out")
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        f"{SHARD1}: 2 tensors",
        f"{SHARD2}: 1 tensors",
        f"merged 1 weights (scale 2.0) into {tmp_path / 'out'}",
    ]


@pytest.mark.parametrize("flag", ["use_dora", "use_rslora"])
def test_rejects_dora_and_rslora_adapters(monkeypatch, tmp_path, flag):
    make_base(tmp_path / "base")
    make_adapter(tmp_path / "adapter", config={"lora_alpha": 4, "r": 2, flag: True})
    with pytest.raises(SystemExit, match="not supported"):
        run(monkeypatch, tmp_path / "base", tmp_path / "adapter", tmp_path / "out")


def test_rejects_a_lora_a_without_its_lora_b(monkeypatch, tmp_path):
    make_base(tmp_path / "base")
    key = "base_model.model.model.layers.0.q_proj.lora_A.weight"
    make_adapter(tmp_path / "adapter", tensors={key: torch.randn(2, 4)})
    with pytest.raises(SystemExit, match="unpaired"):
        run(monkeypatch, tmp_path / "base", tmp_path / "adapter", tmp_path / "out")


def test_rejects_adapter_weights_missing_from_the_base(monkeypatch, tmp_path):
    make_base(tmp_path / "base")
    prefix = "base_model.model.model.layers.9.v_proj"
    tensors = {
        f"{prefix}.lora_A.weight": torch.randn(2, 4),
        f"{prefix}.lora_B.weight": torch.randn(3, 2),
    }
    make_adapter(tmp_path / "adapter", tensors=tensors)
    with pytest.raises(SystemExit, match="1 adapter weights have no base weight"):
        run(monkeypatch, tmp_path / "base", tmp_path / "adapter", tmp_path / "out")


def test_rejects_an_unknown_dtype_choice(monkeypatch, tmp_path):
    with pytest.raises(SystemExit):
        run(monkeypatch, tmp_path / "b", tmp_path / "a", tmp_path / "o", "--dtype", "int8")
