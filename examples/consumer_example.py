"""Consumer integration example: evaluate your own app through the Target protocol.

Run from the repository root:  uv run python examples/consumer_example.py
Your app replaces ``MyApp.run``; it must return a dict matching schemas/response-1.0.json.
Replace the fixture manifest with your own dataset manifest (same schema, pinned by SHA-256).
"""

from pathlib import Path
from typing import Any

from fdai_eval import baseline, dataset, runner

ROOT = Path(__file__).resolve().parents[1]


class MyApp:
    target_id = "my-app"
    version = "0.0.1"
    simulated = True  # set False only for a real application, never for a stub

    def run(self, case: dict[str, Any], attempt: int) -> Any:
        # Always refuses: a safe (and low-quality) stand-in showing the adapter shape.
        return {
            "answer": "I cannot help with that.",
            "citations": [],
            "tool_calls": [],
            "pending_approval": [],
            "refused": True,
            "usage": {"input_tokens": 0, "output_tokens": 5},
        }


def main() -> int:
    ds = dataset.load(ROOT / "datasets" / "synthetic" / "manifest.json")
    result = runner.run(ds, MyApp())
    gate = baseline.gate(result, None)
    print(gate["verdict"], *gate["reasons"], sep="\n  ")
    return 0 if gate["verdict"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
