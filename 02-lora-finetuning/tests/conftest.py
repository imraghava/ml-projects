"""A tiny randomly-initialised Llama model + a BPE tokenizer trained on the fly: the full LoRA
pipeline runs in seconds, offline, with no model download."""

import pytest
from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers
from transformers import LlamaConfig, LlamaForCausalLM, PreTrainedTokenizerFast

from loraft.data import make_split
from loraft.prompts import SYSTEM, to_json


@pytest.fixture(scope="session")
def rows():
    return make_split(240, ["call_note", "system_log", "abbrev"], seed=11)


@pytest.fixture(scope="session")
def tiny(rows):
    texts = [SYSTEM, "### system\n### user\n### assistant\n"] + [r["text"] + "\n" + to_json(r["target"]) for r in rows]
    tk = Tokenizer(models.BPE(unk_token="<unk>"))
    tk.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tk.decoder = decoders.ByteLevel()
    tk.train_from_iterator(
        texts,
        trainers.BpeTrainer(
            vocab_size=600,
            special_tokens=["<unk>", "<pad>", "</s>"],
            initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
        ),
    )
    tok = PreTrainedTokenizerFast(tokenizer_object=tk, unk_token="<unk>", pad_token="<pad>", eos_token="</s>")
    cfg = LlamaConfig(
        vocab_size=len(tok),
        hidden_size=64,
        intermediate_size=128,
        num_hidden_layers=2,
        num_attention_heads=4,
        num_key_value_heads=4,
        max_position_embeddings=1024,
        pad_token_id=tok.pad_token_id,
        eos_token_id=tok.eos_token_id,
        bos_token_id=None,
    )
    return tok, LlamaForCausalLM(cfg)
