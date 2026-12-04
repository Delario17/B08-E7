"""Prepare student 241250078's course-evolved C/Make project for E13/E14."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess


SID = "241250078"
ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / f"{SID}-e13e14"
WORK = ROOT / "work" / f"{SID}-e13e14" / "prepare"


def command(*args: str, cwd: Path) -> str:
    completed = subprocess.run(
        args, cwd=cwd, text=True, capture_output=True, check=True
    )
    return completed.stdout


def write(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def save(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def commit(repo: Path, message: str) -> str:
    command("git", "add", ".", cwd=repo)
    command("git", "commit", "-m", message, cwd=repo)
    return command("git", "rev-parse", "HEAD", cwd=repo).strip()


def main() -> None:
    if DATA.exists():
        raise SystemExit(f"Preserve existing data; refusing to overwrite {DATA}")
    DATA.mkdir(parents=True)
    WORK.mkdir(parents=True, exist_ok=True)
    repo = DATA / "repo"
    repo.mkdir()

    write(
        repo / "Makefile",
        """CFLAGS = -O0
app: main.o helper.o
\tgcc main.o helper.o -o app
main.o: main.c unused.h
\tgcc $(CFLAGS) -c main.c -o main.o
helper.o: helper.c
\tgcc $(CFLAGS) -c helper.c -o helper.o
.PHONY: clean
clean:
\trm -f main.o helper.o app
""",
    )
    write(
        repo / "main.c",
        """#include <stdio.h>
#include "config.h"
int helper(int value);
int main(void){printf("%d\\n",VALUE+helper(VALUE));return 0;}
""",
    )
    write(
        repo / "helper.c",
        "int helper(int sample){return sample>7?1:0;}\n",
    )
    write(repo / "config.h", "#define VALUE 1\n")
    write(repo / "limits.h", "#define LIMIT 7\n")
    write(repo / "unused.h", "#define UNUSED 0\n")
    write(
        repo / "Dockerfile.broken",
        """FROM m.daocloud.io/docker.io/library/python:3.13-slim
WORKDIR /work
COPY main.c helper.c config.h limits.h unused.h Makefile ./
RUN make app
CMD ["./app"]
""",
    )
    write(
        repo / "README.md",
        """# Sensor threshold exercise

This B08 course-evolved project maintains a small sensor threshold rule.
The base hard-codes the threshold; the target moves it to limits.h. The
omitted Make prerequisites are intentional MDFixer inputs. Run
`python3 test_sensor.py` for the executable behavior cases.
""",
    )
    write(
        repo / "test_sensor.py",
        """import pathlib, shutil, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as directory:
    project=pathlib.Path(directory)/'project'
    shutil.copytree(root,project,ignore=shutil.ignore_patterns('.git','app','*.o'))
    parameterized='#include "limits.h"' in (project/'helper.c').read_text()
    cases=[(1,7,1),(9,7,10)]
    if parameterized:
        cases += [(7,5,8),(4,5,4)]
    for value,limit,expected in cases:
        (project/'config.h').write_text(f'#define VALUE {value}\\n')
        (project/'limits.h').write_text(f'#define LIMIT {limit}\\n')
        subprocess.run(['make','clean'],cwd=project,check=True,capture_output=True)
        subprocess.run(['make','app'],cwd=project,check=True,capture_output=True)
        actual=subprocess.check_output(['./app'],cwd=project,text=True).strip()
        assert actual==str(expected),(value,limit,actual,expected)
        print(value,limit,actual,'PASS')
""",
    )

    command("git", "init", "-q", cwd=repo)
    command("git", "config", "user.name", SID, cwd=repo)
    command("git", "config", "user.email", f"{SID}@localhost", cwd=repo)
    base = commit(repo, "241250078 E13 add maintained sensor threshold project")
    base_test = command("python3", "test_sensor.py", cwd=repo)
    write(WORK / "base-tests.log", base_test)

    write(
        repo / "helper.c",
        """#include "limits.h"
int helper(int sample){return sample>LIMIT?1:0;}
""",
    )
    target = commit(repo, "241250078 E13 parameterize threshold dependency")
    target_test = command("python3", "test_sensor.py", cwd=repo)
    write(WORK / "target-tests.log", target_test)

    candidate = DATA / "candidate.Dockerfile"
    write(
        candidate,
        """FROM m.daocloud.io/docker.io/library/python:3.13-slim@sha256:70729b46c69b4f1e97c4822c1af3df53a1476cf5ddc6c087c0c10bc3a5678c2f
WORKDIR /work
RUN sed -i \\
      -e 's|https\\?://deb.debian.org/debian-security|https://mirrors.tuna.tsinghua.edu.cn/debian-security|g' \\
      -e 's|https\\?://security.debian.org/debian-security|https://mirrors.tuna.tsinghua.edu.cn/debian-security|g' \\
      -e 's|https\\?://deb.debian.org/debian|https://mirrors.tuna.tsinghua.edu.cn/debian|g' \\
      /etc/apt/sources.list.d/debian.sources \\
 && apt-get -o Acquire::ForceIPv4=true -o Acquire::Retries=3 update \\
 && apt-get -o Acquire::ForceIPv4=true -o Acquire::Retries=3 install -y --no-install-recommends build-essential \\
 && rm -rf /var/lib/apt/lists/*
COPY main.c helper.c config.h limits.h unused.h Makefile ./
RUN make app
CMD ["./app"]
""",
    )
    candidate_sha = hashlib.sha256(candidate.read_bytes()).hexdigest()
    common = {
        "repo": f"/course/data/{SID}-e13e14/repo",
        "base": base,
        "target": target,
        "candidate": f"/course/data/{SID}-e13e14/candidate.Dockerfile",
        "expected_output": "1",
        "build_timeout": 600,
    }
    save(DATA / "e11-a.json", {"mode": "e11-a", **common})
    save(DATA / "e12.json", {"mode": "e12", **common})
    save(DATA / "timeout.json", {"mode": "e11-b", **common, "build_timeout": 0.01})
    save(DATA / "failed.json", {"mode": "e11-a", **common, "base": "0" * 40})
    manifest = {
        "student": SID,
        "name": "孙博一",
        "source": "B08 course-evolved C/Make sensor threshold project",
        "base": base,
        "target": target,
        "candidate_sha256": candidate_sha,
        "behavior_cases": ["equal", "above", "lowered threshold", "below"],
        "intentional_dependency_faults": [
            ["main.o", "config.h"],
            ["helper.o", "limits.h"],
        ],
        "scope": "local B08 rehearsal; not partner A-group or teacher hidden acceptance",
    }
    save(DATA / "dataset.json", manifest)
    command("git", "bundle", "create", str(DATA / "project.bundle"), "--all", cwd=repo)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
