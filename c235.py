"""C235 little-endian burst storage and checked normalization."""

import argparse
import json
from pathlib import Path

LIMB_BITS = 47
LIMB_MASK = (1 << 47) - 1
PAYLOAD_MASK = (1 << 53) - 1
BURST_MASK = (1 << 192) - 1
FIELDS = (("elem", 9), ("sector", 9), ("die", 8), ("stride", 8), ("flags", 9))


def unsigned(n, width):
    if type(n) is not int or not 0 <= n < 1 << width:
        raise ValueError(f"{n!r} must be an unsigned {width}-bit integer")
    return n


def compute_syndrome_7(val_53):
    unsigned(val_53, 53)
    s = 0
    for i in range(0, 53, 7):
        s ^= (val_53 >> i) & 127
    return s


def lane(i, v):
    return (unsigned(i, 4) << 60) | (compute_syndrome_7(v) << 53) | v


def encode(n):
    unsigned(n, 235)
    return [lane(i, (n >> (47 * i)) & LIMB_MASK) for i in range(5)]


def pack_c235_state(burst_24_bytes, elem=230, sector=184, die=121, stride=210, flags=73):
    if not isinstance(burst_24_bytes, (bytes, bytearray)) or len(burst_24_bytes) != 24:
        raise ValueError("Expected exactly 24 burst bytes")
    n = int.from_bytes(burst_24_bytes, "little")
    shift = 192
    for (_, width), value in zip(FIELDS, (elem, sector, die, stride, flags)):
        n |= unsigned(value, width) << shift
        shift += width
    return encode(n)


def checked(registers):
    if len(registers) != 5:
        raise ValueError("Expected five registers")
    vals = {}
    for r in registers:
        idx = unsigned(r, 64) >> 60
        if idx >= 5 or idx in vals:
            raise ValueError(f"Duplicate or invalid index {idx}")
        v = r & PAYLOAD_MASK
        if compute_syndrome_7(v) != (r >> 53) & 127:
            raise ValueError(f"Syndrome mismatch on limb {idx}")
        vals[idx] = v
    return [vals[i] for i in range(5)]


def normalize_c235_carries(registers, scope="frame"):
    vals = checked(registers)
    if scope not in ("frame", "burst"):
        raise ValueError("Expected frame or burst")
    carry = word = 0
    trace = []
    for i, v in enumerate(vals):
        width = 4 if i == 4 and scope == "burst" else 47
        # R4 has four low burst bits followed by all 43 metadata bits.
        part = v & 15 if width == 4 else v
        total = part + carry
        trace.append(dict(index=i, input=v, incoming=carry, outgoing=total >> width))
        word |= (total & ((1 << width) - 1)) << (47 * i)
        carry = total >> width
    reserved = 0
    if scope == "burst":
        word |= ((vals[4] & LIMB_MASK) >> 4) << 192
        reserved = vals[4] >> 47
    return dict(normalized=encode(word), trace=trace, overflow=carry, separate_top_buffer=reserved, scope=scope)


def unpack_c235_state(registers, scope="frame"):
    result = normalize_c235_carries(registers, scope)
    word = sum((r & LIMB_MASK) << (47 * i) for i, r in enumerate(result["normalized"]))
    meta = word >> 192
    for key, width in FIELDS:
        result[key] = meta & ((1 << width) - 1)
        meta >>= width
    result["pm_flag"] = result["flags"] >> 8
    result["burst_bytes"] = (word & BURST_MASK).to_bytes(24, "little")
    return result


def hexregs(regs):
    return [f"0x{r:016X}" for r in regs]


def inspect(regs, scope):
    state = unpack_c235_state(regs, scope)
    b = state.pop("burst_bytes")
    repacked = pack_c235_state(b, **{k: state[k] for k, _ in FIELDS})
    raw = sum(v << (47 * i) for i, v in enumerate(checked(regs)))
    recovered = sum(v << (47 * i) for i, v in enumerate(checked(repacked)))
    recovered += state["overflow"] << (192 if scope == "burst" else 235)
    recovered += state["separate_top_buffer"] << 235
    if repacked != state["normalized"] or raw != recovered:
        raise ValueError("Reconstruction failed")
    state.update(registers=hexregs(regs), normalized=hexregs(repacked), burst_hex=b.hex(), verified=True)
    return state


def main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--c235-help", action="help")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--c235-pack", action="store_true")
    g.add_argument("--c235-unpack", type=Path)
    g.add_argument("--c235-verify", type=Path, nargs="+")
    p.add_argument("--file", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--scope", choices=("burst", "frame"))
    for key, _ in FIELDS:
        p.add_argument("--element" if key == "elem" else "--" + key, dest=key, type=lambda s: int(s, 0))
    a = p.parse_args(argv)
    options = {k: getattr(a, k) for k, _ in FIELDS if getattr(a, k) is not None}
    if a.c235_pack:
        if not a.file:
            p.error("Supply --file BURST")
        b = a.file.read_bytes()
        result = inspect(pack_c235_state(b, **options), a.scope or "frame")
        if result["burst_hex"] != b.hex():
            raise ValueError("Burst round trip failed")
    else:
        if a.file or options:
            p.error("Input bytes and metadata options require --c235-pack")
        reports = []
        seen = {}
        for index, path in enumerate(a.c235_verify or [a.c235_unpack]):
            doc = json.loads(path.read_text())
            if isinstance(doc, list):
                doc = {"registers": doc}
            if not isinstance(doc, dict) or not isinstance(doc.get("registers"), list):
                raise ValueError("Expected a register array or pack report")
            regs = [int(v, 0) if isinstance(v, str) else v for v in doc["registers"]]
            report = inspect(regs, a.scope or doc.get("scope", "frame"))
            for key in (
                "burst_hex",
                "elem",
                "sector",
                "die",
                "stride",
                "flags",
                "pm_flag",
                "overflow",
                "separate_top_buffer",
                "normalized",
                "trace",
            ):
                if key in doc and doc[key] != report[key] and (not a.scope or a.scope == doc.get("scope", "frame")):
                    raise ValueError(f"Stored {key} disagrees with registers")
            report["previous_register_matches"] = [seen.get(v) for v in sorted(regs)]
            seen.update({v: index for v in regs})
            reports.append(report)
        result = reports if len(reports) > 1 else reports[0]
    text = json.dumps(result, indent=2)
    if a.out:
        blob = bytes.fromhex(result["burst_hex"]) if a.c235_unpack else (text + "\n").encode()
        with a.out.open("xb") as f:
            f.write(blob)
        if a.out.read_bytes() != blob:
            raise ValueError("Output readback failed")
    print(text)
