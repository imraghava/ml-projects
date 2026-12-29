"""The language models. The real one is an open model run locally with Hugging Face transformers (greedy decoding,
so the same question gives the same answer); tests use a scripted stand-in."""
import os

MODEL_ID = os.environ.get("EVIDENCE_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")


class HFModel:
    def __init__(self, model_id=MODEL_ID, max_new_tokens=160):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.name = model_id
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(model_id)
        self.model = AutoModelForCausalLM.from_pretrained(model_id, torch_dtype=torch.float32)
        self.model.eval()
        self.max_new_tokens = max_new_tokens

    def to(self, device):
        self.model.to(device)
        return self

    def __call__(self, system, user):
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        ids = self.tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt").to(self.model.device)
        with self.torch.no_grad():
            out = self.model.generate(ids, max_new_tokens=self.max_new_tokens, do_sample=False, temperature=None, top_p=None,
                                      top_k=None, pad_token_id=self.tok.eos_token_id)
        return self.tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True).strip()


class ScriptedModel:
    """For tests: returns canned answers by keyword."""
    name = "scripted"

    def __init__(self, rules, default="Not supported by the evidence."):
        self.rules, self.default, self.calls = rules, default, []

    def __call__(self, system, user):
        self.calls.append((system, user))
        q = user.split("Question:")[-1].lower()
        for key, ans in self.rules:
            if key in q:
                return ans
        return self.default
