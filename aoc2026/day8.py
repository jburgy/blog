import math


def at(seed: str, pos: int) -> str:
    num = len(seed)
    while num <= pos:
        n = (math.isqrt(8 * (pos - num) + 1) - 1) // 2
        block_start = num + n * (n + 1) // 2
        pos = 2 * n - (pos - block_start)
    return seed[pos]


span = range(11528, 11528 + 16)
print("".join(at("fgncvprw", i) for i in span))
print("".join(at("fgncvprw", i + 10**14) for i in span))
