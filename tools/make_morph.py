"""Build data/morph.js (word tahqiq: segments, root, lemma, grammar) from the Quranic Arabic Corpus.

Source: quran-morphology.txt from https://github.com/mustafa0x/quran-morphology
        (a corrected fork of the Quranic Arabic Corpus Morphology v0.4, corpus.quran.com, GNU GPL).

    python tools/make_morph.py path/to/quran-morphology.txt data/pages.js data/morph.js

Output (one JS file, loaded by the app the first time a word is tapped):
    MORPH.R  roots            ["سمو", ...]
    MORPH.L  lemmas           ["اسْم", ...]
    MORPH.LR root of a lemma  [index into R, or -1]
    MORPH.F  feature strings  ["N|M|GEN", ...]   (part of speech first; ROOT and LEM taken out)
    MORPH.A  per surah, per ayah: one string; words separated by " ", segments by "+",
             a segment is  text,feature,lemma  (indices in base 36; lemma empty when none)
Word numbers follow the app's own text (data/pages.js): where the corpus writes بَعْدَمَا as one word
and the Indo-Pak text writes بَعْدَ مَا, the corpus word is split in two.
"""
import collections
import json
import re
import sys


def read_pages(path):
    t = open(path, encoding="utf-8").read()
    P = json.JSONDecoder().raw_decode(t, t.index("{"))[0]
    words = collections.defaultdict(list)
    for n in range(1, 611):
        pg = P[str(n)]
        s, a = pg["u"], pg["a"]
        for ln in pg["lines"]:
            if ln.get("t") == "s":
                s, a = ln["n"], 1
                continue
            if ln.get("t") == "b":
                continue
            for tok in ln["w"].split(" "):
                if tok.startswith("@"):
                    continue
                if tok.startswith("#"):
                    a = int(tok[1:]) + 1
                    continue
                words[(s, a)].append(tok)
    return words


def main(src, pages, out):
    app = read_pages(pages)
    ayahs = collections.defaultdict(lambda: collections.defaultdict(list))   # (s,a) -> word -> [segments]
    for line in open(src, encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 4:
            continue
        s, a, w, _g = map(int, p[0].split(":"))
        feats = p[3].split("|") if p[3] else []
        root = lem = None
        rest = [p[2]]
        for f in feats:
            if f.startswith("ROOT:"):
                root = f[5:]
            elif f.startswith("LEM:"):
                lem = f[4:]
            elif f:
                rest.append(f)
        text = p[1].replace(" ", " ")              # إِلْ يَاسِينَ (37:130) is one word with a space in it
        if "," in text or "+" in text:
            raise SystemExit("separator in segment text at " + p[0])
        ayahs[(s, a)][w].append((text, "|".join(rest), lem, root))

    R, L, LR, F = [], [], [], []
    ri, li, fi = {}, {}, {}

    def idx(table, index, v):
        if v not in index:
            index[v] = len(table)
            table.append(v)
        return index[v]

    A = []
    split = 0
    for (s, a) in sorted(ayahs):
        ws = [ayahs[(s, a)][k] for k in sorted(ayahs[(s, a)])]
        n_app = len(app[(s, a)])
        if len(ws) != n_app:                                     # بَعْدَمَا → بَعْدَ + مَا
            fixed = []
            for segs in ws:
                if len(segs) == 2 and segs[0][2] == "بَعْد" and segs[1][2] == "ما" and len(ws) + 1 == n_app:
                    fixed += [[segs[0]], [segs[1]]]
                    split += 1
                else:
                    fixed.append(segs)
            ws = fixed
        if len(ws) != n_app:
            raise SystemExit("word count differs in %d:%d (%d vs %d)" % (s, a, len(ws), n_app))
        enc = []
        for segs in ws:
            parts = []
            for text, f, lem, root in segs:
                k = ""
                if lem:
                    k = idx(L, li, (lem, root))
                    k = base36(k)
                parts.append("%s,%s,%s" % (text, base36(idx(F, fi, f)), k))
            enc.append("+".join(parts))
        while len(A) < s:
            A.append([])
        A[s - 1].append(" ".join(enc))

    lemmas = []
    for lem, root in L:
        lemmas.append(lem)
        LR.append(idx(R, ri, root) if root else -1)
    data = {"R": R, "L": lemmas, "LR": LR, "F": F, "A": A}
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("// Word tahqiq. Quranic Arabic Corpus Morphology (corpus.quran.com, GNU GPL), corrected fork\n")
        fh.write("// github.com/mustafa0x/quran-morphology. Built by tools/make_morph.py.\n")
        fh.write("var MORPH=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("ayahs %d, roots %d, lemmas %d, feature sets %d, split %d" % (sum(map(len, A)), len(R), len(L), len(F), split))


def base36(n):
    d = "0123456789abcdefghijklmnopqrstuvwxyz"
    s = ""
    while True:
        s = d[n % 36] + s
        n //= 36
        if not n:
            return s


if __name__ == "__main__":
    main(*sys.argv[1:4])
