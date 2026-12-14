import os; out = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"; os.makedirs(out, exist_ok=True)
open(os.path.join(out, "entry.txt"), "w", encoding="utf-8").write("Sorry I'm late — the elevator stopped on every floor so each neighbor could personally update me on their weekend.")
