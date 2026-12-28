# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "numpy",
#     "pillow",
#     "puzzlekit",
#     "tesserocr",
# ]
#
# [tool.uv.sources]
# puzzlekit = { git = "https://github.com/jburgy/puzzlekit.git", branch = "main" }
# ///
# pragma: exclude file

import ast
import base64
import bz2
import codecs
import email
import gzip
import hashlib
import io
import re
import wave
import zlib
from calendar import isleap
from contextlib import redirect_stdout
from collections.abc import Iterable
from datetime import date
from difflib import ndiff
from functools import cache
from itertools import batched, combinations, groupby, product
from keyword import iskeyword
from math import isqrt
from pickle import loads
from string import ascii_lowercase
from tempfile import TemporaryDirectory
from typing import cast
from urllib import error, parse, request
from xmlrpc import client
from zipfile import ZipFile

import numpy as np
import tesserocr
from PIL import Image, ImageDraw, ImageFile, ImageFilter, ImageOps, ImageSequence
from puzzlekit import Grid, Vec, dijkstra, ints


def asurl(name: str, ext: str = "html", parent: str = "def") -> str:
    return f"https://www.pythonchallenge.com/pc/{parent}/{name}.{ext}"


passwords = request.HTTPPasswordMgrWithDefaultRealm()
opener = request.build_opener(request.HTTPBasicAuthHandler(passwords))


def login(parent: str, un: str, pw: str) -> None:
    url = f"https://www.pythonchallenge.com/pc/{parent}/"
    passwords.add_password(None, url, un, pw)


def fetch(name: str, ext: str = "html", parent: str = "def", **headers: str) -> bytes:
    url = asurl(name, ext=ext, parent=parent)
    with opener.open(request.Request(url, headers=headers)) as response:
        return response.read()


def picture(name: str, ext: str, parent: str) -> Image.Image:
    return Image.open(io.BytesIO(fetch(name, ext=ext, parent=parent)))


def comments(name: str, parent: str = "def") -> list[str]:
    page = fetch(name, parent=parent).decode()
    return re.findall(r"<!--(.*?)-->", page, re.DOTALL)


def zero(n: int) -> str:
    """expect: 274877906944, redirects to map"""
    return str(n)


def translate(s: str) -> str:
    """expect: ocr"""
    table = str.maketrans(ascii_lowercase, ascii_lowercase[2:] + ascii_lowercase[:2])
    return s.translate(table)


def ocr(page: str) -> str:
    """expect: equality"""
    return "".join(filter(str.isalpha, comments(page)[-1]))


def equality(page: str) -> str:
    """expect: linkedlist"""
    pattern = re.compile("(?<=[a-z][A-Z]{3})([a-z])(?=[A-Z]{3}[a-z])")
    return "".join(pattern.findall(comments(page)[-1]))


def linkedlist(nothing: int, key: str = "nothing") -> tuple[str, str]:
    """expect: peak.html, or a message in the cookies if key is busynothing"""
    bits = []
    while True:
        with opener.open(asurl("linkedlist", f"php?{key}={nothing}")) as response:
            parts = (response.getheader("Set-Cookie") or "").partition(";")
            if parts[1] == ";" and parts[0].startswith("info="):
                bits.append(parts[0][len("info=") :])
            parts = response.read().decode().rpartition(" ")
            if parts[1] == " " and parts[0].endswith(f"and the next {key} is"):
                nothing = int(parts[2])
            elif parts[0] == "Yes. Divide by two and keep" and parts[2] == "going.":
                nothing //= 2
            else:
                message = parse.unquote_to_bytes("".join(bits).replace("+", " "))
                return parts[2], bz2.decompress(message).decode()


def peak() -> str:
    '''Hint: "pronounce it"'''
    return "pickle"


def banner(name: str) -> str:
    """expect: banner reading 'Channel'"""
    lines = loads(fetch(name, "p"))
    return "\n".join("".join(char * count for char, count in line) for line in lines)


def channel(name: str, nothing) -> str:
    """expect: hockey"""
    comments = []
    with ZipFile(io.BytesIO(fetch(name, "zip"))) as myzip:
        while True:
            name = f"{nothing}.txt"
            comments.append(myzip.getinfo(name).comment.decode())
            with myzip.open(name) as file:
                parts = file.read().decode().rpartition(" ")
                if parts[1] == " " and parts[0] == "Next nothing is":
                    nothing = int(parts[2])
                else:
                    break
    return "".join(comments)


def hockey(art: str) -> str:
    """expect: oxygen, spelled by the letters which draw the word hockey"""
    return "".join(dict.fromkeys(filter(str.isalpha, art))).lower()


def oxygen(name: str) -> str:
    """expect: integrity"""
    data = np.asarray(picture(name, "png", "def"))
    text = "".join(map(chr, data[48, :608:7, 0]))
    assert text.startswith("smart guy, you made it. the next level is ")
    return "".join(map(chr, ast.literal_eval(text[42:])))


def integrity() -> tuple[str, str]:
    """expect: credentials for return/good"""
    un = (
        b"BZh91AY&SYA\xaf\x82\r\x00\x00\x01\x01\x80\x02\xc0\x02"
        b"\x00 \x00!\x9ah3M\x07<]\xc9\x14\xe1BA\x06\xbe\x084"
    )
    pw = (
        b"BZh91AY&SY\x94$|\x0e\x00\x00\x00\x81\x00\x03$ "
        b"\x00!\x9ah3M\x13<]\xc9\x14\xe1BBP\x91\xf08"
    )
    return bz2.decompress(un).decode(), bz2.decompress(pw).decode()


def good(name: str) -> Image.Image:
    lines = comments(name, parent="return")[-1].splitlines()
    first = tuple(map(int, "".join(lines[4:22]).split(",")))
    second = tuple(map(int, "".join(lines[24:29]).split(",")))

    image = Image.new("RGB", (500, 500))
    draw = ImageDraw.Draw(image)
    draw.polygon(first, fill="white")
    draw.polygon(second, fill="white")
    return image


def bull() -> int:
    """expect: 5808, see https://oeis.org/A005150"""
    x = "1"
    for _ in range(30):
        x = "".join(str(len(list(g))) + k for k, g in groupby(x))
    return len(x)


def cave(name: str) -> Image.Image:
    return Image.fromarray(np.asarray(picture(name, "jpg", "return"))[::2, ::2])


def evil2(name: str) -> list[Image.Image]:
    data = fetch(name, "gfx", "return")
    ImageFile.LOAD_TRUNCATED_IMAGES = True  # ty: ignore[invalid-assignment]
    return [Image.open(io.BytesIO(data[start::5])) for start in range(5)]


def disproportional(name: str) -> str:
    """expect: 555-ITALY for Bert, 555-VIOLIN for Leopold"""
    with client.ServerProxy(
        "https://www.pythonchallenge.com/pc/phonebook.php"
    ) as proxy:
        return cast(str, proxy.phone(name))


def italy(name: str) -> Image.Image:
    """expect: cat, coiled up from the outside in"""
    (strip,) = np.asarray(picture(name, "png", "return"))
    image = np.empty((100, 100, 3), dtype=strip.dtype)
    rest = image
    while rest.size:
        width = rest.shape[1]
        rest[0], strip = strip[:width], strip[width:]
        rest = np.rot90(rest[1:])  # a view, so this fills image
    return Image.fromarray(image)


def uzi() -> date:
    start = next(year for year in range(1006, 1997, 10) if isleap(year))
    years = [
        year for year in range(start, 1997, 20) if date(year, 1, 26).isoweekday() == 1
    ]
    return date(years[-2], 1, 27)


def mozart(name: str) -> Image.Image:
    x = np.asarray(picture(name, "gif", "return"))
    y = np.empty_like(x)
    for i in range(len(x)):
        row = x[i, :]
        y[i, :] = np.roll(row, -int(np.argwhere(row == 195)[0, 0]))
    return Image.fromarray(y)


def violin(name: str, message: str) -> str:
    cookie = f"info={parse.quote(message)}"
    return fetch(name, "php", "stuff", Cookie=cookie).decode()


def balloons(name: str) -> Image.Image:
    data = np.asarray(picture(name, "jpg", "return"))
    width = data.shape[1] // 2
    return Image.fromarray(data[:, width:, :] - data[:, :width, :])


def brightness(name: str) -> dict[str, Image.Image]:
    a = []
    b = []
    lines = gzip.decompress(fetch(name, "gz", "return")).decode()
    for line in lines.splitlines(keepends=True):
        a.append(line[:53].rstrip() + "\n")
        b.append(line[56:])
    acc = {prefix: bytearray() for prefix in "-+ "}
    for delta in ndiff(a, b):
        if delta[0] in acc:
            acc[delta[0]].extend(int(c, 16) for c in delta[2:].rstrip().split())
    return {prefix: Image.open(io.BytesIO(buf)) for prefix, buf in acc.items()}


def butterfly(name: str) -> bytes:
    """expect: a recording of someone saying idiot"""
    message = email.message_from_string(comments(name, parent="hex")[-1][1:-2])
    payload = next(
        cast(bytes, part.get_payload())
        for part in message.walk()
        if part.get_filename() == "indian.wav"
    )
    with wave.open(io.BytesIO(base64.b64decode(payload))) as indian:
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as result:
            result.setnchannels(indian.getnchannels())
            result.setsampwidth(indian.getsampwidth() // 2)
            result.setframerate(indian.getframerate() * 2)
            frames = indian.readframes(indian.getnframes())
            wave.big_endian = 1  # pyright: ignore[reportAttributeAccessIssue]  # ty: ignore[missing-attribute]
            result.writeframes(frames)
    return buffer.getvalue()


def idiot(name: str) -> ZipFile:
    def get(start: int) -> tuple[bytes, int, int, int]:
        """content from start, then where it starts, ends and could end"""
        url = asurl(name, ext="jpg", parent="hex")
        headers = {"Range": f"bytes={start}-"}
        with opener.open(request.Request(url, headers=headers)) as response:
            first, last, length = map(
                int, re.findall(r"\d+", response.headers["Content-Range"])
            )
            return response.read(), first, last, length

    _, _, last, length = get(0)
    for _ in range(5):
        text, _, last, length = get(last + 1)
        print(text.decode(), end="")
    text, first, _, _ = get(length + 1)
    print(text.decode(), end="")
    print(get(first - 1)[0].decode(), end="")
    return ZipFile(io.BytesIO(get(1152983631)[0]))


def package(myzip: ZipFile) -> tuple[bytes, str]:
    """expect: copper"""
    data = myzip.read("package.pack", pwd=b"invader"[::-1])
    magics = {b"x\x9c": (zlib.decompress, " "), b"BZ": (bz2.decompress, "#")}
    logs = []
    while True:
        if data[:2] in magics:
            decompress, log = magics[data[:2]]
            data = decompress(data)
        elif data[:-3:-1] in magics:
            data, log = data[::-1], "\n"
        else:
            return data[::-1], "".join(logs)
        logs.append(log)


def white(name: str) -> Image.Image:
    """expect: bonus"""
    image = Image.new("L", (300, 60))
    letter = x = y = 0
    for frame in ImageSequence.Iterator(picture(name, "gif", "hex")):
        bbox = frame.convert("L").getbbox()
        assert bbox is not None
        dx, dy = bbox[0] - 100, bbox[1] - 100
        if dx == dy == 0:
            letter += 1
            x, y = 50 * letter, 30
        x += dx
        y += dy
        image.putpixel((x, y), 255)
    return image


def bonus() -> str:
    """expect: ambiguity"""
    with redirect_stdout(io.StringIO()):  # importing this prints it
        import this

    match = re.search(r"In the face of (\w+)", codecs.decode(this.s, "rot13"))
    assert match is not None
    return match[1]


def maze(name: str) -> ZipFile:
    """expect: maze.jpg reading 'lake'"""
    image = picture(name, "png", "hex").convert("RGB")
    grid = Grid(cast(list[list[list[int]]], np.asarray(image).tolist()))
    wall = [255, 255, 255]
    start, end = Vec(0, grid.width - 2), Vec(grid.height - 1, 1)

    def step(pos: Vec) -> list[tuple[Vec, int]]:
        # A*: Dijkstra with each cost shifted by the change in distance to the exit
        return [
            (q, 1 + q.manhattan(end) - pos.manhattan(end))
            for _, q, color in grid.neighbors(pos)
            if color != wall
        ]

    _, preds = dijkstra([start], step, goal=lambda pos: pos == end)
    route = [end]
    while previous := preds[route[-1]]:
        route.append(previous[0])
    red = bytes(grid[pos][0] for pos in reversed(route))
    return ZipFile(io.BytesIO(red[1::2]))


def lake(name: str) -> Image.Image:
    """expect: decent"""
    image = Image.new("RGB", (300, 300))
    for i in range(25):
        with wave.open(io.BytesIO(fetch(f"{name}{i + 1}", "wav", "hex"))) as wav:
            frames = wav.readframes(wav.getnframes())
        row, col = divmod(i, 5)
        image.paste(Image.frombytes("RGB", (60, 60), frames), (60 * col, 60 * row))
    return image


def decent(broken: bytes, md5: str) -> Image.Image:
    """expect: speed, + boat because the page is "missing the boat" """
    for i, byte in product(range(len(broken)), range(256)):
        fixed = broken[:i] + bytes([byte]) + broken[i + 1 :]
        if hashlib.md5(fixed).hexdigest() == md5:
            with ZipFile(io.BytesIO(fixed)) as myzip:
                return Image.open(io.BytesIO(myzip.read("mybroken.gif")))
    raise ValueError(f"no single byte change matches {md5}")


def zigzag(name: str) -> tuple[Image.Image, list[str]]:
    """expect: not (key) word, credentials for ring/bell"""
    image = picture(name, "gif", "hex")
    index = np.asarray(image)
    color = np.asarray(image.convert("L"))
    breaks = np.zeros(index.size, dtype=bool)
    breaks[1:] = index.flat[1:] != color.flat[:-1]
    words = bz2.decompress(index.ravel()[breaks].tobytes()).decode().split()
    return (
        Image.fromarray(breaks.reshape(index.shape)),
        [
            word
            for word in dict.fromkeys(words)
            if not iskeyword(word) and word not in {"exec", "print"}  # Python 2
        ],
    )


def bell(name: str) -> str:
    """expect: whodunnit().split()[0] ?"""
    green = np.asarray(picture(name, "png", "ring"), dtype=int)[:, :, 1]
    diffs = np.abs(np.diff(green.reshape(-1, 2))).ravel()
    return "".join(map(chr, diffs[diffs != 42]))


def guido(name: str) -> str:
    """expect: yankeedoodle"""
    _, _, silence = fetch(name, parent="ring").decode().partition("</html>\n")
    return bz2.decompress(bytes(map(len, silence.splitlines()))).decode()


def yankeedoodle(name: str) -> tuple[Image.Image, str]:
    """expect: formula used to decode the text, look at grandpa"""
    x = fetch(name, "csv", "ring").decode().replace(",", " ").split()
    pixels = np.array(x, dtype=float).reshape(139, 53).T * 255
    text = "".join(
        chr(int(a[5] + b[5] + c[6])) for a, b, c in batched(x[: len(x) // 3 * 3], 3)
    )
    return Image.fromarray(pixels.astype(np.uint8)), text


def mandelbrot(name: str) -> Image.Image:
    """expect: the Arecibo message"""
    actual = np.asarray(picture(name, "gif", "rock"), dtype=int)
    height, width = actual.shape
    left, top, dx, dy, iterations = 0.34, 0.57, 0.036, 0.027, 128
    y, x = np.ogrid[height - 1 : -1 : -1, :width]
    c = (left + x * dx / width) + 1j * (top + y * dy / height)
    z = np.zeros_like(c)
    expected = np.zeros_like(actual)
    for _ in range(iterations - 1):
        inside = np.abs(z) <= 2
        z[inside] = z[inside] ** 2 + c[inside]
        expected += np.abs(z) <= 2
    diffs = actual - expected
    return Image.fromarray(diffs[diffs != 0].reshape(73, 23) > 0)


EMPTY, FILLED = 1, 2


def placements(clue: list[int], length: int) -> np.ndarray:
    """one row per way to fit the runs in clue into a line"""
    spare = length - sum(clue) + 1
    fits = [
        [
            FILLED if any(s <= i < s + run for s, run in zip(starts, clue)) else EMPTY
            for i in range(length)
        ]
        for gaps in combinations(range(spare), len(clue))
        for starts in [[g + sum(clue[:k]) for k, g in enumerate(gaps)]]
    ]
    return np.array(fits, dtype=np.uint8)


def nonogram(name: str) -> Image.Image:
    """expect: warmup draws an arrow pointing up, up draws a python"""
    text = fetch(name, "txt", "rock").decode()
    _, rows, cols = (
        [ints(line) for line in section.splitlines() if line.strip()]
        for section in re.split(r"#.*\n", text)[1:]
    )

    # each cell is the set of values it can still take
    grid = np.full((len(rows), len(cols)), EMPTY | FILLED, dtype=np.uint8)
    lines = [*zip(grid, rows), *zip(grid.T, cols)]
    fits = [placements(clue, len(line)) for line, clue in lines]
    while (grid == EMPTY | FILLED).any():
        before = grid.copy()
        for i, (line, _) in enumerate(lines):
            fits[i] = fits[i][(fits[i] & line).all(axis=1)]
            line[:] = np.bitwise_or.reduce(fits[i], axis=0)
        if (grid == before).all():
            raise ValueError("no line settles another cell, needs guessing")
    return Image.fromarray(grid == FILLED)


def beer(name: str) -> Image.Image:
    """expect: one letter per square, the framed ones spell gremlins"""
    pixels = np.asarray(picture(name, "png", "rock")).ravel()
    size = isqrt(len(pixels))
    sheet = Image.new("L", (11 * size, 3 * size))
    i = 0
    while len(pixels):
        side = isqrt(len(pixels))
        row, col = divmod(i, 11)
        square = Image.fromarray(pixels.reshape(side, side))
        sheet.paste(ImageOps.autocontrast(square), (col * size, row * size))
        pixels = pixels[pixels < np.unique(pixels)[-2]]
        i += 1
    return sheet


def draw(art: str, blanks: str = " ") -> Image.Image:
    lines = art.splitlines()
    width = max(map(len, lines))
    ink = np.array([[c not in blanks for c in line.ljust(width)] for line in lines])
    return Image.fromarray(ink).convert("L").resize((6 * width, 12 * len(lines)))


@cache
def reader() -> tesserocr.PyTessBaseAPI:
    """Tesseract with its small English model, which wheels leave out"""
    url = "https://github.com/tesseract-ocr/tessdata_fast/raw/4.1.0/eng.traineddata"
    with TemporaryDirectory() as folder:
        request.urlretrieve(url, f"{folder}/eng.traineddata")
        return tesserocr.PyTessBaseAPI(path=folder, psm=tesserocr.PSM.SINGLE_LINE)


def see(image: Image.Image) -> list[str]:
    """a line of text in image, assuming first bright then blue ink"""
    rgb = np.asarray(image.convert("RGB"), dtype=int)
    bright = rgb.max(axis=2)
    blue = 3 * (rgb[:, :, 2] - rgb[:, :, :2].max(axis=2))
    texts = []
    for ink in (bright, blue):
        gray = Image.fromarray(ink.clip(0, 255).astype(np.uint8))
        gray = ImageOps.autocontrast(gray).filter(ImageFilter.MedianFilter(3))
        if bbox := gray.point(lambda v: 255 * (v > 100)).getbbox():
            # Tesseract expects print: black on white, about 40 pixels tall
            line = gray.crop(bbox)
            line = line.resize((max(1, line.width * 40 // line.height), 40))
            line = ImageOps.expand(line.point(lambda v: 255 * (v <= 100)), 20, 255)
            reader().SetImage(line)
            texts.append("".join(reader().GetUTF8Text().split()).lower())
    return [text for text in texts if text]


def visit(level: int, names: Iterable[str], how: str, parent: str = "def") -> str:
    """content of the first page in names which exists, so wrong answers stop here"""
    names = list(names)
    for name in names:
        try:
            page = fetch(parse.quote(name), parent=parent).decode()
        except error.HTTPError as e:
            if e.code != 404:
                raise
        else:
            print(f"{level:2} {parent + '/' + name:22} {how}", flush=True)
            return page
    raise LookupError(f"level {level}: none of {names} is a page")


def main() -> None:
    """answers marked "by hand" are riddles or images which OCR can't read"""
    visit(1, [zero(2**38)], "2**38")
    visit(2, [translate("map")], "shift the alphabet by 2")
    visit(3, [ocr("ocr")], "letters in the noise")
    visit(4, [equality("equality")], "one small letter, three big bodyguards")
    visit(5, [linkedlist(12345)[0].removesuffix(".html")], "follow the numbers")
    print(f"   {peak()}")
    visit(6, see(draw(banner("banner"))), "OCR of the unpickled banner")
    art = channel("channel", 90052)
    visit(6, see(draw(art, blanks=" *")), "OCR of the zip comments")
    visit(7, [hockey(art)], "letters used to draw hockey")
    visit(8, [oxygen("oxygen")], "grey levels are characters")

    login("return", *integrity())
    good("good")
    visit(9, ["good"], "bz2 credentials", "return")
    visit(10, ["bull"], "by hand: the dots draw a bull", "return")
    visit(11, [str(bull())], "look and say", "return")
    cave("cave")
    visit(12, ["evil"], "by hand: every other pixel says evil", "return")
    # the last of the five images is struck out
    parts = product(*map(see, evil2("evil2")[:4]))
    visit(13, map("".join, parts), "OCR of interleaved images", "return")
    phone = disproportional("Bert")
    visit(14, [phone[4:].lower()], f"Bert's number is {phone}", "return")
    italy("wire")
    page = visit(14, ["cat"], "by hand: the spiral is a cat", "return")
    name = page.partition("<b>")[2].partition("</b>")[0]
    visit(15, [name], "the cat's name", "return")
    visit(16, ["mozart"], f"by hand: born on {uzi()}", "return")
    # the word is noisy and slopes down by about 35 degrees
    word = mozart("mozart").convert("L").crop((20, 40, 640, 480))
    for smooth in (ImageFilter.MedianFilter(3), ImageFilter.GaussianBlur(3)):
        word = word.filter(smooth)
    word = ImageOps.autocontrast(word).point(lambda v: 255 * (v > 150))
    names = see(word.rotate(35, expand=True))
    visit(17, names, "OCR of aligned rows", "return")
    _, message = linkedlist(12345, "busynothing")
    print(f"   {message}")
    print(f"   Leopold's number is {disproportional('Leopold')}")
    reply = violin("violin", message.split('"')[1])
    name = re.findall(r"(\w+)\.<", reply)[0]
    visit(18, [name], "Leopold's reply to the flowers", "return")
    balloons("balloons")
    visit(18, ["brightness"], "by hand: what differs", "return")
    deltas = brightness("deltas")

    login("hex", see(deltas["+"])[0], see(deltas["-"])[0])
    names = re.findall(r"/(\w+)\.html", " ".join(see(deltas[" "])))
    visit(19, names, "OCR of the diff, which has credentials too", "hex")
    butterfly("bin")
    visit(20, ["idiot2"], "by hand: the wav says idiot", "hex")
    level21 = idiot("unreal")
    print(f"21 {level21.namelist()} in the picture's Content-Range")
    message, logs = package(level21)
    how = f"OCR of the log, {message.decode()}"
    visit(22, see(draw(logs)), how, "hex")
    white("white")
    visit(23, ["bonus"], "by hand: the joystick draws bonus", "hex")
    visit(24, [bonus()], "import this", "hex")
    level24 = maze("maze")
    photo = Image.open(level24.open("maze.jpg"))
    visit(25, see(photo), "OCR of a zip along the maze's path", "hex")
    lake("lake")
    visit(26, ["decent"], "by hand: the wavs are tiles", "hex")
    # md5 from the auto-reply to an apology sent to leopold.moz@pythonchallenge.com
    gif = decent(level24.read("mybroken.zip"), md5="bbb8b499a0eef99b52c7f13f4e78c24b")
    names = [f"{word}boat" for word in see(gif)]
    visit(27, names, "OCR of the repaired gif + the missing boat", "hex")
    _, (path, *credentials) = zigzag("zigzag")

    *_, parent, name = path.removesuffix(".html").split("/")
    login(parent, *credentials)
    visit(28, [name], "words which aren't key words", parent)
    how = f"by hand: {bell('bell')}"
    visit(29, ["guido"], how, "ring")
    message = guido("guido")
    visit(30, re.findall(r"\w+", message)[-1:], message, "ring")
    _, message = yankeedoodle("yankeedoodle")
    names = re.findall(r"look at (\w+)", message)
    visit(31, names, "text decoded with the formula in the csv", "ring")

    login("rock", "kohsamui", "thailand")
    visit(31, ["grandpa"], "by hand: he stands on Koh Samui", "rock")
    mandelbrot("mandelbrot")
    visit(32, ["arecibo"], "by hand: 1679 pixels off", "rock")
    nonogram("warmup")
    visit(32, ["up"], "by hand: the nonogram is an arrow", "rock")
    nonogram("up")
    visit(32, ["python"], "by hand: the nonogram is a python", "rock")
    visit(33, ["beer"], "by hand: not as in free...", "rock")
    beer("beer2")
    page = visit(34, ["gremlins"], "by hand: the framed letters", "rock")
    print(f"   {page.partition('<title>')[2].partition('</title>')[0]}")


if __name__ == "__main__":
    main()
