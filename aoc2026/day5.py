from collections.abc import Iterable

def trypressing() -> Iterable[set[int]]:
    buttons = [
        lambda x: x // 3,
        lambda x: x * 10 + 7,
        lambda x: x * 9,
        lambda x: int(str(x).replace("0", "1")),
        lambda x: x * 10 + 9,
        lambda x: x * 6,
        lambda x: int(str(x)[:-1]) if x > 9 else 0,
        lambda x: int(str(x).replace("1", "9")),
        lambda x: int(oct(x)[2:]),
    ]

    nums = set()
    seed = {0}
    while seed:
        seed = {
            y
            for x in seed
            for f in buttons
            if (y := f(x)) < 10_000
        }
        seed -= nums
        nums.update(seed)
        yield nums


for step, nums in enumerate(trypressing(), start=1):
    if step == 3:
        print(sum(nums))
else:
    print(sum(nums))
