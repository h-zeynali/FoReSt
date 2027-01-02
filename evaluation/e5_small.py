"""Optional local CPU encoder for the stage 4B benchmark."""

from hashlib import file_digest
from time import perf_counter

REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
ARTIFACT_SHA256 = (
    "ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665",
    "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
)


class E5Small:
    def __init__(self, directory):
        self.model = directory / "model.onnx"
        self.tokenizer_file = directory / "tokenizer.json"
        fingerprints = []
        for path in (self.model, self.tokenizer_file):
            with path.open("rb") as stream:
                fingerprints.append(file_digest(stream, "sha256").hexdigest())
        if tuple(fingerprints) != ARTIFACT_SHA256:
            raise ValueError(
                f"Local artifacts do not match E5 Small revision {REVISION}"
            )
        self.fingerprints = tuple(fingerprints)
        self.session = None
        self.load_seconds = None

    def load(self):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        start = perf_counter()
        settings = ort.SessionOptions()
        settings.intra_op_num_threads = 1
        settings.inter_op_num_threads = 1
        settings.enable_cpu_mem_arena = False
        settings.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        self.tokenizer = Tokenizer.from_file(str(self.tokenizer_file))
        self.np = np
        self.session = ort.InferenceSession(
            str(self.model), settings, providers=["CPUExecutionProvider"]
        )
        self.load_seconds = perf_counter() - start

    def encode(self, role, text):
        if self.session is None:
            self.load()
        tokens = self.tokenizer.encode(f"{role}: {text}")
        if len(tokens.ids) > 512:
            raise ValueError("The benchmark expects one short passage per witness")
        feeds = {
            "input_ids": tokens.ids,
            "attention_mask": tokens.attention_mask,
            "token_type_ids": tokens.type_ids,
        }
        hidden = self.session.run(
            ["last_hidden_state"],
            {
                item.name: self.np.array([feeds[item.name]], dtype="int64")
                for item in self.session.get_inputs()
            },
        )[0][0]
        mask = self.np.asarray(tokens.attention_mask, dtype=bool)
        vector = hidden[mask].mean(axis=0)
        return (vector / self.np.linalg.norm(vector)).tolist()
