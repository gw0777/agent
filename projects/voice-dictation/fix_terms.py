#!/usr/bin/env python3
"""받아쓴 글의 과목명·과정명을 교육과정 데이터의 정식 명칭으로 맞춘다.

    python fix_terms.py 받아쓴글.txt            # 고친 글은 화면에, 내역은 stderr에
    python fix_terms.py 받아쓴글.txt -o 결과.txt  # 이미 있는 파일은 덮어쓰지 않는다

- 띄어쓰기와 'AI→에이아이' 같은 읽기 차이만 자동으로 고친다.
- 철자가 다른 말은 고치지 않고 '후보'로만 알린다.
- 'N과목 M학점'이 데이터에 없는 조합이면 '숫자 확인'으로 알린다.
"""
import argparse
import difflib
import json
import re
import sys
from pathlib import Path

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "hwp-sports-wellness/data/curriculum.json"
SPOKEN = {"AI": ["AI", "에이아이"], "EMG": ["EMG", "이엠지"]}
PARTICLES = re.compile(r"(으로|에서|까지|부터|은|는|이|가|을|를|의|에|로|와|과|도)?[.,!?]*$")


def load(path=DEFAULT_DATA):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    tracks = data["tracks"]
    names = [t["name"] for t in tracks] + [c["name"] for t in tracks for c in t["courses"] if c["name"]]

    def total(ts):
        cs = [c for t in ts for c in t["courses"]]
        return len(cs), sum(c["credits"] or 0 for c in cs)

    groups = {t["group"] for t in tracks}
    pairs = {total([t]) for t in tracks} | {total([t for t in tracks if t["group"] == g]) for g in groups}
    return names, pairs | {total(tracks)}


def pattern(name):
    parts = []
    for tok in re.findall(r"AI|EMG|\S", name):
        alts = SPOKEN.get(tok, [tok])
        parts.append("(?:" + "|".join(r"[ \t]*".join(map(re.escape, a)) for a in alts) + ")")
    return re.compile(r"(?<![가-힣A-Za-z])" + r"[ \t]*".join(parts), re.I)


def fix(text, names):
    """(고친 글, [(원래, 정식)]) — 긴 이름부터 맞추고, 한 번 맞춘 자리는 다시 건드리지 않는다."""
    hits = []
    for name in sorted(names, key=len, reverse=True):
        for m in pattern(name).finditer(text):
            if all(m.end() <= s or m.start() >= e for s, e, _ in hits):
                hits.append((m.start(), m.end(), name))
    changes, out, pos = [], [], 0
    for s, e, name in sorted(hits):
        if text[s:e] != name:
            changes.append((text[s:e], name))
        out += [text[pos:s], name]
        pos = e
    return "".join(out) + text[pos:], changes


def suggest(text, names, cutoff=0.8):
    """정식 명칭과 비슷하지만 철자가 다른 말 [(들린 말, 후보)]"""
    compact = {n.replace(" ", ""): n for n in names}
    found = []
    for line in text.splitlines():
        words, i = re.sub(r"[|()\[\]*#>]|^\s*\d+\.", " ", line).split(), 0
        while i < len(words):
            best = (0, None, 1)
            for n in range(1, 7):
                if i + n > len(words):
                    break
                raw = PARTICLES.sub("", " ".join(words[i:i + n]))
                key = raw.replace(" ", "")
                if key in compact:
                    best = (0, None, n)
                    break
                for c in compact:
                    if c.startswith(key):  # '스포츠 산업'처럼 일반 명사로 쓴 말
                        continue
                    r = difflib.SequenceMatcher(None, key, c).ratio()
                    if r >= cutoff and r > best[0]:
                        best = (r, (raw, compact[c]), n)
            if best[1]:
                found.append(best[1])
            i += best[2]
    return found


def check_numbers(text, pairs):
    found = re.findall(r"(\d+)\s*(?:개\s*)?과목[,\s]*(\d+)\s*학점", text)
    return [f"{a}과목 {b}학점" for a, b in found if (int(a), int(b)) not in pairs]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", type=Path)
    p.add_argument("-o", "--output", type=Path)
    p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    a = p.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    names, pairs = load(a.data)
    fixed, changes = fix(a.file.read_text(encoding="utf-8-sig"), names)
    if a.output:
        try:
            with a.output.open("x", encoding="utf-8") as f:
                f.write(fixed)
        except FileExistsError:
            sys.exit(f"이미 있는 파일이라 덮어쓰지 않았습니다: {a.output}")
    else:
        sys.stdout.write(fixed)
    log = [f"[고침] {x} → {y}" for x, y in changes]
    log += [f"[후보] {x} → {y}? (직접 확인)" for x, y in suggest(fixed, names)]
    log += [f"[숫자 확인] {x} — 교육과정 데이터에 없는 조합" for x in check_numbers(fixed, pairs)]
    print("\n" + ("\n".join(log) or "바꾼 것 없음"), file=sys.stderr)


if __name__ == "__main__":
    main()
