"""Verify the wheel launcher's grid ABI, pointer lifetime and hook order."""
# RUN: %PYTHON %s
import ctypes
from unittest.mock import patch

from triton.backends.riscv import wheel_launcher as launcher


def check():
    events = []
    def kernel(rank, descriptor, scalar, gx, gy, gz, x, y, z):
        memref = ctypes.cast(descriptor, ctypes.POINTER(launcher._MemRef)).contents
        assert (rank, memref.allocated, memref.aligned, memref.offset) == (0, 123, 123, 0)
        assert scalar == 2.5 and (gx, gy, gz) == (2, 2, 1)
        events.append((x, y, z))

    launch = launcher.make_launcher({0: "*fp32", 1: "fp32", 2: "constexpr"})
    args = (2, 2, 1, None, b"object", (None,) * 6 + ("kernel",), "metadata",
            lambda meta: events.append(("enter", meta)), lambda meta: events.append(("exit", meta)))
    with patch.object(launcher, "_kernel", return_value=kernel):
        launch(*args, 123, 2.5, 17)
        assert events == [("enter", "metadata"), (0, 0, 0), (0, 1, 0),
                          (1, 0, 0), (1, 1, 0), ("exit", "metadata")]
        for address in (-1, 1 << 100):
            try:
                launch(*args, address, 2.5, 17)
            except OverflowError:
                continue
            raise AssertionError("out-of-range pointer accepted")


check()
