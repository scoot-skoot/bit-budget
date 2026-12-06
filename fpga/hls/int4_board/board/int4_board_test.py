"""Run the INT4 decoder overlay on the PYNQ-Z2 and compare it with NumPy golden values.

On the board (Jupyter, same folder as int4_board.bit / int4_board.hwh):
    %run int4_board_test.py
On a laptop (no pynq): runs the same checks against a software model of the register map,
which tests the packing/unpacking code but NOT the hardware.

Register map: proj_int4_board/solution1/impl/ip/drivers/int4_decode_v1_0/src/xint4_decode_hw.h
"""

import time

import numpy as np

# Offsets from xint4_decode_hw.h (HLS renamed in/out to in_r/out_r).
CTRL = 0x00   # bit 0 ap_start, bit 1 ap_done (clear on read), bit 2 ap_idle, bit 3 ap_ready
SCALE = 0x10  # 2 x fp16, word n = scale[2n] in bits 15:0, scale[2n+1] in bits 31:16
IN_R = 0x20   # 32 x uint8, word n = in_r[4n] in bits 7:0 ... in_r[4n+3] in bits 31:24
OUT_R = 0x80  # 64 x fp16, word n = out_r[2n] in bits 15:0, out_r[2n+1] in bits 31:16

N, GROUP, NBYTES, NSCALES = 64, 32, 32, 2
AP_START, AP_DONE = 0x1, 0x2

# Same tolerance as fpga/hls/int4/int4_decode_tb.cpp.
REL_TOL, ABS_TOL = 1e-3, 1e-3


# ---------- test vectors ----------

def tb_vectors():
    """The three cases from int4_decode_tb.cpp: all 16 nibble codes, scales 0.5 / 0.37 / 0."""
    packed = np.array([0x10, 0x32, 0x54, 0x76, 0x98, 0xBA, 0xDC, 0xFE] * 4, dtype=np.uint8)
    cases = [(0.5, 0.37), (0.37, 0.0), (0.0, 0.5)]
    return [(f"tb{i}", packed, np.array(s, dtype=np.float16)) for i, s in enumerate(cases)]


def random_vectors(n=20, seed=0):
    """Extra seeded cases: random bytes, random FP16 scales over a wide range (incl. negative)."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        packed = rng.integers(0, 256, NBYTES, dtype=np.uint8)
        mag = 2.0 ** rng.uniform(-14, 8, NSCALES)          # ~6e-5 .. 256
        sign = rng.choice([-1.0, 1.0], NSCALES)
        out.append((f"rand{i}", packed, (sign * mag).astype(np.float16)))
    return out


def golden(packed, scales):
    """FP16 golden: unpack low nibble first, sign-extend, one FP16 multiply by the group scale.

    NumPy multiplies float16 by computing in float32 and rounding once to float16. The float32
    product of two float16 values is exact (11 + 11 significand bits < 24), so the result is
    the correctly rounded (round-to-nearest-even) FP16 product.
    """
    lo = (packed & 0x0F).astype(np.int8)
    hi = (packed >> 4).astype(np.int8)
    nib = np.empty(N, dtype=np.int8)
    nib[0::2], nib[1::2] = lo, hi
    vals = np.where(nib >= 8, nib - 16, nib).astype(np.float16)
    return vals * np.repeat(scales, GROUP)  # float16 * float16 -> float16


# ---------- register packing ----------

def write_bytes(ip, base, data):
    words = np.asarray(data, dtype=np.uint8).view("<u4")  # 4 bytes per word, byte 0 in bits 7:0
    for k, w in enumerate(words):
        ip.write(base + 4 * k, int(w))


def write_fp16(ip, base, data):
    words = np.asarray(data, dtype=np.float16).view("<u4")  # element 2n in bits 15:0
    for k, w in enumerate(words):
        ip.write(base + 4 * k, int(w))


def read_fp16(ip, base, n):
    words = np.array([ip.read(base + 4 * k) for k in range(n // 2)], dtype="<u4")
    return words.view(np.float16)


def run_once(ip, packed, scales, timeout_s=1.0):
    write_bytes(ip, IN_R, packed)
    write_fp16(ip, SCALE, scales)
    t0 = time.perf_counter()
    ip.write(CTRL, AP_START)
    while not (ip.read(CTRL) & AP_DONE):
        if time.perf_counter() - t0 > timeout_s:
            raise TimeoutError("ap_done never set")
    dt = time.perf_counter() - t0
    return read_fp16(ip, OUT_R, N), dt


# ---------- comparison ----------

def compare(name, got, exp):
    gb, eb = got.view(np.uint16), exp.view(np.uint16)
    bad = np.nonzero(gb != eb)[0]
    g32, e32 = got.astype(np.float32), exp.astype(np.float32)
    rel = np.abs(g32 - e32) / np.maximum(np.abs(e32), ABS_TOL)
    tol_ok = int(np.sum(rel <= REL_TOL))
    print(f"{name:7s} bit-exact {N - len(bad):2d}/{N}  within tol {tol_ok:2d}/{N}")
    for i in bad:
        print(f"        idx {i:2d}: expected 0x{eb[i]:04x} ({exp[i]}), got 0x{gb[i]:04x} ({got[i]})")
    return len(bad), N - tol_ok


class SoftIP:
    """Software model of the AXI-Lite register map (laptop only), for checking the packing code."""

    def __init__(self):
        self.mem = {}

    def write(self, off, val):
        self.mem[off] = val & 0xFFFFFFFF
        if off == CTRL and val & AP_START:
            words = np.array([self.mem.get(IN_R + 4 * k, 0) for k in range(NBYTES // 4)], "<u4")
            sw = np.array([self.mem.get(SCALE + 4 * k, 0) for k in range(NSCALES // 2)], "<u4")
            res = golden(words.view(np.uint8), sw.view(np.float16)).view("<u4")
            for k, w in enumerate(res):
                self.mem[OUT_R + 4 * k] = int(w)
            self.mem[CTRL] = AP_DONE

    def read(self, off):
        return self.mem.get(off, 0)


def main():
    try:
        from pynq import Overlay
        ol = Overlay("int4_board.bit")
        print("IPs:", list(ol.ip_dict.keys()))
        ip = ol.int4_decode_0
        print("Running on the PYNQ-Z2 PL.")
    except ImportError:
        ip = SoftIP()
        print("pynq not found: using the software register model (NOT hardware).")

    vectors = tb_vectors() + random_vectors()
    total_bad = total_tol_bad = 0
    times = []
    for name, packed, scales in vectors:
        got, dt = run_once(ip, packed, scales)
        times.append(dt)
        b, t = compare(name, got, golden(packed, scales))
        total_bad += b
        total_tol_bad += t

    nvals = N * len(vectors)
    print(f"\n{len(vectors)} vectors, {nvals} values")
    print(f"bit-exact: {nvals - total_bad}/{nvals}   within tolerance: {nvals - total_tol_bad}/{nvals}")
    print("BIT EXACT on every vector" if total_bad == 0 else "NOT bit exact (see mismatches above)")
    t_us = np.array(times) * 1e6
    print(f"start->done wall time (Python + AXI overhead, NOT the HLS latency): "
          f"median {np.median(t_us):.1f} us, min {t_us.min():.1f} us, max {t_us.max():.1f} us")


if __name__ == "__main__":
    main()
