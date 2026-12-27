"""Reads the lines of story.json aloud with Kokoro, a free voice model (Apache 2.0) that runs on the laptop.

The finished lines are kept in voice/, so this is needed only when the words change. It needs its own packages and 86 MB of
model files, which are not in this folder:
    pip install kokoro-onnx soundfile
    model_q8f16.onnx and af_heart.bin from https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX
    python voice.py <folder with the two files>
"""
import json
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
import soundfile as sf
from kokoro_onnx.tokenizer import Tokenizer

HERE, MODEL, RATE = Path(__file__).parent, Path(sys.argv[1]), 24000
VOICE = sys.argv[2] if len(sys.argv) > 2 else "af_heart"
OUT = Path(sys.argv[3]) if len(sys.argv) > 3 else HERE / "voice"
# People do not talk at one speed: quick for the small talk, slower where a number has to land
SPEED = {"hook": 1.1, "one": 0.85, "triple": 0.96, "late": 0.79, "fix": 0.84, "type": 0.84, "range": 0.74, "six": 0.92, "phone": 0.88, "homes": 1.0,
         "hidden": 0.78, "safe": 0.9, "cross": 0.88, "ten": 0.92, "better": 0.95, "next": 0.92, "git": 0.76}


# The model learned with its own signs for some sounds, one letter instead of two. With the signs of the normal tool it sounds stiff
SIGNS = [("ɡˈɪt hˈʌb", "ɡˈɪthˌʌb"), ("ˈɔflaɪn", "ˌɔflˈaɪn"), ("oʊ", "O"), ("eɪ", "A"), ("aɪ", "I"), ("aʊ", "W"), ("ɔɪ", "Y"), ("dʒ", "ʤ"), ("tʃ", "ʧ"), ("ɜːɹ", "ɜɹ"),
         ("ɜː", "ɜɹ"), ("ɚɹ", "əɹ"), ("ɚ", "əɹ"), ("dəl", "dᵊl"), ("pəl", "pᵊl"), ("ɐ", "ə"), ("ː", ""), ("ɾ", "T")]


def main():
    OUT.mkdir(exist_ok=True)
    options = ort.SessionOptions()
    options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC      # the higher levels crash with this model
    words, model = Tokenizer(), ort.InferenceSession(str(MODEL / "model_q8f16.onnx"), options, providers=["CPUExecutionProvider"])
    styles = np.fromfile(MODEL / f"{VOICE}.bin", dtype=np.float32).reshape(-1, 1, 256)
    for line in json.loads((HERE / "story.json").read_text(encoding="utf-8")):
        signs = words.phonemize(line["say"], "en-us")
        for old, new in SIGNS:
            signs = signs.replace(old, new)
        tokens = words.tokenize(signs)
        sound = model.run(None, {"input_ids": np.array([[0, *tokens, 0]], np.int64), "style": styles[len(tokens)],
                                 "speed": np.array([SPEED.get(line["id"], 1.0)], np.float32)})[0].ravel()
        loud = np.flatnonzero(np.abs(sound) > 0.012)
        sound = sound[max(0, loud[0] - 700):loud[-1] + 2600]            # the silence around the words is cut off
        sf.write(OUT / f"{line['id']}.wav", sound, RATE, subtype="PCM_16")
        print(f"{line['id']:8s} {len(sound) / RATE:5.2f} s  {len(line['say'].split()) / len(sound) * RATE * 60:4.0f} words a minute")


if __name__ == "__main__":
    main()
