def firstnonquestion(s: str) -> str:
    t = s.lstrip("?")
    return t[0] if t else "?"


def match(prefix: str, barcode: str) -> bool:
    replaced = "".join(
        firstnonquestion(barcode[i :: len(prefix)]) if c == "?" else c
        for i, c in enumerate(prefix)
    )
    repeat = replaced * (len(barcode) // len(replaced) + 1)
    for s, t in zip(barcode, repeat[: len(barcode)], strict=True):
        if s not in ("?", t):
            return False
    return True


def shortest(barcode: str) -> int:
    return next(
        (i for i in range(1, len(barcode)) if match(barcode[:i], barcode)), len(barcode)
    )


with open("aoc2026/day4input.txt") as file:
    lines = [line.rstrip() for line in file]

print(sum(shortest(line.rstrip()) for line in lines))
print(shortest("".join(lines)))
