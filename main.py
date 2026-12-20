from os import listdir, makedirs; makedirs('/output', exist_ok=True)
from itertools import groupby
from sys import byteorder

letters = [None] * 128
pieces = [None] * 128
for k in range(97, 123):
    letters[k] = bytes((k,))
    pieces[k] = [letters[k] + str(n).encode() for n in range(32)]


def general(data, p=pieces, b=letters):
    return b''.join([p[k][n] if (n := len([*g])) < 32 else b[k] + str(n).encode() for k, g in groupby(data)])


def singleton(data, p=pieces, b=letters):
    size = len(data)
    buf = bytearray(2 * size)
    buf[::2] = data
    buf[1::2] = b'1' * size
    ones = bytes(buf)
    del buf
    runs = []
    find = data.find
    for k in range(97, 123):
        pair = b[k] * 2
        start = find(pair)
        while start >= 0:
            end = start + 2
            while end < size and data[end] == k:
                end += 1
            runs.append((start, end - start, k))
            start = find(pair, end)
    runs.sort()
    out = []
    add = out.append
    pos = 0
    for start, n, k in runs:
        add(ones[pos:2 * start])
        add(p[k][n] if n < 32 else b[k] + str(n).encode())
        pos = 2 * (start + n)
    add(ones[pos:])
    return b''.join(out)


def block_info(word, p=pieces):
    runs = [(k, len([*g])) for k, g in groupby(word.to_bytes(8, byteorder))]
    first, a = runs[0]
    last, z = runs[-1]
    single = len(runs) == 1
    middle = None if single else b''.join([p[k][n] for k, n in runs[1:-1]])
    return first, a, middle, last, z, single


def compact(data, p=pieces, b=letters):
    words = memoryview(data + b'\x00' * (-len(data) % 8)).cast('Q')
    cache = {}
    get = cache.get
    out = []
    add = out.append
    k = -1
    n = 0
    for word in words:
        info = get(word)
        if info is None:
            info = cache[word] = block_info(word)
        first, a, middle, last, z, single = info
        if k == first:
            n += a
            if single:
                continue
            add(p[k][n] if n < 32 else b[k] + str(n).encode())
        else:
            if k >= 0:
                add(p[k][n] if n < 32 else b[k] + str(n).encode())
            if single:
                k, n = first, a
                continue
            add(p[first][a])
        if middle:
            add(middle)
        k, n = last, z
    if k > 0:
        add(p[k][n] if n < 32 else b[k] + str(n).encode())
    return b''.join(out)


name, = listdir('/input')
with open('/input' + '/' + name, 'rb') as f:
    data = f.read().rstrip(b'\r\n')
size = len(data)
if size < 8192:
    answer = general(data)
else:
    sample = data[:2048]
    seen = bytearray(128)
    distinct = runs = 0
    prev = -1
    for k in sample:
        if k != prev:
            runs += 1
            prev = k
            if not seen[k]:
                seen[k] = 1
                distinct += 1
    if runs == 1 and data.count(letters[prev]) == size:
        answer = letters[prev] + str(size).encode()
    elif 2048 / runs < 1.35:
        answer = singleton(data)
    elif distinct <= 4 and 2048 < 8 * runs:
        answer = compact(data)
    else:
        answer = general(data)
with open('/output' + '/' + name[:-2] + 'out', 'wb') as f:
    f.write(answer)
