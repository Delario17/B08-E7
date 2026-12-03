import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "labs/e13e14"))

import orchestrate

orchestrate.PORTS = {
    role: port + 1000
    for role, port in orchestrate.PORTS.items()
}

request = json.loads(Path(sys.argv[1]).read_text())
result = orchestrate.execute(request, Path(sys.argv[2]).resolve())

print(json.dumps({
    "status": result["status"],
    "job_id": result["job_id"],
    "trace_id": result["trace_id"],
    "error": result.get("error"),
}, ensure_ascii=False, indent=2))

raise SystemExit(0 if result["status"] == "SUCCEEDED" else 1)
