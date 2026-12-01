from collections import Counter
from math import prod
from operator import itemgetter

with open("aoc2026/day1input.txt", "rt") as lines:
    counts = Counter(int(line.strip()) for line in lines)

print(prod(map(itemgetter(0), counts.most_common(3))))
print(prod(map(itemgetter(0), counts.most_common()[-3:])))
