"""Exercise the source environment migration with isolated plugin registries."""

# RUN: %PYTHON %s

import os
from pathlib import Path
import subprocess
import sys
import tempfile

script = Path(__file__).resolve().parents[2] / "scripts/env.sh"
with tempfile.TemporaryDirectory() as tmp:
    pkg = Path(tmp) / "triton"
    pkg.mkdir()
    (pkg / "__init__.py").touch()
    (pkg / "backends.py").write_text(
        'import os\nbackends = dict.fromkeys(os.environ["TEST_BACKENDS"].split())\n'
    )
    for plugins, requested, expected in (
        ("riscv", "triton_shared", "riscv"),
        ("riscv triton_shared", "triton_shared", "triton_shared"),
        ("triton_shared", "triton_shared", "triton_shared"),
        ("", "triton_shared", "triton_shared"),
        ("riscv", "nvidia", "nvidia"),
    ):
        result = subprocess.run(
            [
                "bash",
                "-c",
                'source "$1" && echo "$TRITON_DEFAULT_BACKEND"',
                "bash",
                str(script),
            ],
            env={
                **os.environ,
                "PATH": os.pathsep.join(
                    (str(Path(sys.executable).parent), os.environ["PATH"])
                ),
                "PYTHONPATH": tmp,
                "TEST_BACKENDS": plugins,
                "TRITON_DEFAULT_BACKEND": requested,
            },
            text=True,
            capture_output=True,
            check=True,
        )
        assert result.stdout.strip() == expected, (plugins, result)
        assert ("deprecated" in result.stderr) == (expected != requested), (
            plugins,
            result,
        )
