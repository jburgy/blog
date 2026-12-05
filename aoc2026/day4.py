def match(prefix: str, barcode: str) -> bool:
    replaced = "".join(
        (barcode[i :: len(prefix)].lstrip("?") or "?")[0] if c == "?" else c
        for i, c in enumerate(prefix)
    )
    return all(
        s in ("?", t)
        for s, t in zip(
            barcode, replaced * (len(barcode) // len(replaced) + 1), strict=False
        )
    )


def shortest(barcode: str) -> int:
    return next(
        (i for i in range(1, len(barcode)) if match(barcode[:i], barcode)), len(barcode)
    )


with open("aoc2026/day4input.txt") as file:
    lines = [line.rstrip() for line in file]

print(sum(shortest(line.rstrip()) for line in lines))
print(shortest("".join(lines)))
