"""Build data/irab.js: the i'rab (إعراب) of every word, as Arabic sentences in the madrasa style, from MASAQ.

Source: MASAQ.tsv from the MASAQ dataset (Morphologically-Analyzed and Syntactically-Annotated Quran),
        Majdi Sawalha et al., Mendeley Data, https://data.mendeley.com/datasets/9yvrzxktmr (CC BY 4.0).

    python tools/make_irab.py path/to/MASAQ.tsv data/pages.js data/irab.js

Output:
    IRAB.T  the distinct i'rab texts (lines separated by "\\n"; a line may start with "label: ")
    IRAB.A  per surah, per ayah: the index (base 36) of the text of each word, separated by " "; "" when none
Word numbers follow the app's own text (data/pages.js). Where MASAQ writes two words as one (حَيْثُمَا, مَا دُمْتَ)
or one word as two (يَا قَوْمِ), the words are matched by their letters.
"""
import collections
import difflib
import json
import re
import sys

# ---------------------------------------------------------------- names
ROLE = {
    "AGNT": "فاعل", "OBJ": "مفعول به", "SUBJ": "مبتدأ", "SUBJ_DELA": "مبتدأ مؤخر", "PRED": "خبر",
    "GEN_CONS": "مضاف إليه", "CONJ_N": "معطوف", "ADJ": "صفة", "APPOS": "بدل", "CIRCUM": "حال",
    "ADV_TIME": "ظرف زمان", "ADV_PLCE": "ظرف مكان", "PASS_SUBJ": "نائب فاعل", "VOC": "منادى",
    "COGN": "مفعول مطلق", "SUBS_COG_ACC": "نائب عن المفعول المطلق", "ACC_SPECIF": "تمييز",
    "PURP": "مفعول لأجله", "COMIT": "مفعول معه", "EXCP": "مستثنى", "PREP_OBJ": "اسم مجرور",
    "SUBJ_COP_PART": "اسم إنّ", "PART_COP_PRED": "خبر إنّ", "SUBJ_COP_V": "اسم كان", "V_COP_PRED": "خبر كان",
    "SUBJ_NEG_CAT": "اسم لا النافية للجنس", "NEG_CAT_PRED": "خبر لا", "INTENCIF": "توكيد",
    "NOUN_CONS": "مضاف", "NUM_COMP": "عدد مركب", "ACRON": "حروف مقطعة",
}
PARTICLE = {
    "PREP": "حرف جر", "CONJ": "حرف عطف", "VOC_PART": "حرف نداء", "PART_CONDITION": "حرف شرط",
    "PART_JUSSIVE": "حرف جزم", "PART_INTERROG": "حرف استفهام", "PART_EXCEPT": "أداة استثناء",
    "ANNUL_PART": "حرف ناسخ مشبه بالفعل", "SUBOR_CONJ": "حرف مصدري", "SUBOR_ANN_CONJ": "حرف مصدري ناسخ",
    "CERT_PART": "حرف تحقيق", "COMPL": "حرف مصدري", "PART_PREV": "كافة", "PART_INHIB": "كافة",
    "EXPLET": "حرف زائد", "SUBJUNC_PART": "حرف نصب", "NEG_MAA": "ما النافية", "NEG": "حرف نفي",
    "NEG_PROH": "لا الناهية", "NEG_CAT": "لا النافية للجنس",
}
TAG_PARTICLE = {                 # for NON_INFLECT: the name comes from the morphological tag
    "NEG_PART": "حرف نفي", "EXCEPT_PART": "أداة استثناء", "CERT_PART": "حرف تحقيق", "FUTURE_PART": "حرف استقبال",
    "INTERROG_PART": "حرف استفهام", "EMPHATIC_NUN": "نون التوكيد", "PROTECT_NUN": "نون الوقاية",
    "KAAFA_MAKFOUFA": "كافة", "VOC_PART": "حرف نداء", "CONJ": "حرف عطف", "PREP": "حرف جر",
    "SUBJUNC_PART": "حرف نصب", "JUSSIVE_PART": "حرف جزم", "CONDITION_PART": "حرف شرط", "ANNUL_PART": "حرف ناسخ",
    "INF_ANNUL_PART": "حرف مصدري ناسخ", "NOON_V5": "نون النسوة",
}
VERB_ROLE = {"IV": "فعل مضارع", "IV_PASS": "فعل مضارع مبني للمجهول", "IV_COP": "فعل مضارع ناقص",
             "CV": "فعل أمر", "CV_COP": "فعل أمر ناقص", "INTERJ_CV": "اسم فعل أمر", "INTERJ_PV": "اسم فعل ماض",
             "INTERJ_IV": "اسم فعل مضارع"}
VERB_TAG = {"PV": "فعل ماض", "PV_PASS": "فعل ماض مبني للمجهول", "UNINFLECTED_VERB": "فعل جامد"}
INV_NOUN = {"JONT_PRON": "ضمير متصل", "DISJ_INV_PRON": "ضمير منفصل", "DISJ_PRON": "ضمير منفصل",
            "REL_PRON": "اسم موصول", "DEM_NOUN": "اسم إشارة", "COND_NOUN": "اسم شرط", "INTROG_NOUN": "اسم استفهام"}
CASE_ADJ = {"NOMINATIVE": "مرفوع", "ACCUSATIVE": "منصوب", "GENITIVE": "مجرور", "JUSSIVE": "مجزوم"}
CASE_OF = {"NOMINATIVE": "رفعه", "ACCUSATIVE": "نصبه", "GENITIVE": "جره", "JUSSIVE": "جزمه"}
MAHALL = {"NOMINATIVE": "رفع", "ACCUSATIVE": "نصب", "GENITIVE": "جر", "JUSSIVE": "جزم"}
SIGN = {"DHAMMA": "الضمة", "FATHA": "الفتحة", "KASRA": "الكسرة", "SUKUN": "السكون", "NUN": "ثبوت النون",
        "DEL_NUN": "حذف النون", "YAA": "الياء", "WAW": "الواو", "ALIF": "الألف", "IMP_DHAMMA": "الضمة المقدرة",
        "IMP_FATHA": "الفتحة المقدرة", "IMP_KASRA": "الكسرة المقدرة",
        "FATHA_DIPTOTE": "الفتحة نيابة عن الكسرة لأنه ممنوع من الصرف", "DEL_VOWEL": "حذف حرف العلة"}
BINA = {"DHAMMA": "الضم", "FATHA": "الفتح", "KASRA": "الكسر", "SUKUN": "السكون", "IMP_DHAMMA": "الضم المقدر",
        "IMP_FATHA": "الفتح المقدر", "IMP_KASRA": "الكسر المقدر", "DEL_NUN": "حذف النون", "NUN": "ثبوت النون",
        "DEL_VOWEL": "حذف حرف العلة", "YAA": "الياء", "WAW": "الواو", "ALIF": "الألف"}
SENT = {"VERB_SNT": "الجملة الفعلية", "NOM_SNT": "الجملة الاسمية", "PHRASE": "شبه الجملة",
        "COND_SNT": "جملة الشرط", "NON_GOV_SNT": "الجملة", "DER_GERND_CLS": "المصدر المؤول"}
FUNC = {"PRED": ("خبر", "رفع"), "PART_COP_PRED": ("خبر إنّ", "رفع"), "V_COP_PRED": ("خبر كان", "نصب"),
        "PASS_SUBJ": ("نائب فاعل", "رفع"), "NEG_CAT_PRED": ("خبر لا", "رفع"), "CIRCUM": ("حال", "نصب"),
        "APPOS": ("بدل", ""), "AGNT": ("فاعل", "رفع"), "ADJ": ("صفة", "")}
PRON_TAGS = re.compile(r"^(SUBJ_PRON|OBJ_PRON|POSS_PRON.*|PRON|PRON_.*|PVSUFF_SUBJ.*|IVSUFF_SUBJ.*|CVSUFF_SUBJ.*|NOON_V5)$")
PRON_INV = ("JONT_PRON", "DISJ_INV_PRON", "DISJ_PRON")
ROLE_CASE = {"AGNT": "NOMINATIVE", "PASS_SUBJ": "NOMINATIVE", "SUBJ_COP_V": "NOMINATIVE", "SUBJ": "NOMINATIVE",
             "OBJ": "ACCUSATIVE", "SUBJ_COP_PART": "ACCUSATIVE", "PREP_OBJ": "GENITIVE", "GEN_CONS": "GENITIVE"}
PREFIX_NAME = {"و": "الواو", "ف": "الفاء", "ب": "الباء", "ل": "اللام", "ك": "الكاف", "س": "السين", "أ": "الهمزة", "ا": "الهمزة"}
SUFFIX_NAME = {"ون": "الواو", "وا": "الواو", "و": "الواو", "ت": "التاء", "ه": "الهاء", "ي": "الياء", "ك": "الكاف",
               "ن": "النون", "ا": "الألف", "نا": "نا", "هم": "هم", "هما": "هما", "هن": "هن", "كم": "كم",
               "كما": "كما", "كن": "كن", "ها": "ها", "تم": "التاء", "تمو": "التاء", "تما": "التاء", "تن": "التاء", "ين": "الياء"}


def is_pron(tag):
    return bool(PRON_TAGS.match(tag))


def unit_text(row, st):
    """One i'rab unit (a role and the status chosen for it) as an Arabic sentence."""
    tag, role = row["tag"], row["role"]
    inv, case, mark = (st or {}).get("inv", ""), (st or {}).get("case", ""), (st or {}).get("mark", "")
    cons = "، وهو مضاف" if (st or {}).get("cons") == "CONSTRUCT" else ""
    if role in PARTICLE or (role == "NON_INFLECT") or (not role and tag in TAG_PARTICLE):
        name = PARTICLE.get(role) or TAG_PARTICLE.get(tag, "حرف")
        return name + (" مبني على " + BINA[mark] if mark in BINA else "") + " لا محل له من الإعراب"
    if role in VERB_ROLE or tag in VERB_TAG or (not role and tag.startswith("IV")):
        name = VERB_ROLE.get(role) or VERB_TAG.get(tag) or "فعل مضارع"
        if not role and tag.startswith("IV") and inv == "INVAR":       # tagged present but built (مبني): do not guess the tense
            name = "فعل مبني للمجهول" if "PASS" in tag else "فعل"
        if name.startswith("اسم فعل"):
            return name + " مبني لا محل له من الإعراب"
        if inv == "DECLN" and case in CASE_ADJ and not name.startswith("فعل أمر"):
            return name + " " + CASE_ADJ[case] + " وعلامة " + CASE_OF[case] + " " + SIGN.get(mark, "")
        return name + (" مبني على " + BINA[mark] if mark in BINA else " مبني")
    rname = ROLE.get(role, "")
    if inv == "DECLN":
        if role == "PREP_OBJ":
            return "اسم مجرور بحرف الجر وعلامة جره " + SIGN.get(mark, "الكسرة") + cons
        if case in CASE_ADJ:
            return (rname or "اسم") + " " + CASE_ADJ[case] + " وعلامة " + CASE_OF[case] + " " + SIGN.get(mark, "") + cons
        return rname or ""
    kind = INV_NOUN.get(inv) or ("ضمير متصل" if is_pron(tag) else "") or         ("اسم موصول" if tag == "REL_PRON" else "اسم إشارة" if tag.startswith("DEM_PRON") else "اسم استفهام" if tag == "INTERROG_PRON" else "")
    if role == "PREP_OBJ":
        rname = "جر بحرف الجر"
    bina = " مبني على " + BINA[mark] if mark in BINA else " مبني"
    if not kind and not rname:
        return ""
    if case in MAHALL and rname:
        mah = " في محل " + (rname if role == "PREP_OBJ" else MAHALL[case] + " " + rname)
        return (kind + bina + mah) if kind else (rname + bina + " في محل " + MAHALL[case])
    return (kind or rname) + bina + ((" " + rname) if kind and rname else "")


def word_irab(rows, stem_label):
    """rows: the MASAQ rows of one word (in order) -> list of lines."""
    units = [r for r in rows if r["role"] or r["tag"] in VERB_TAG or (r["type"] != "Other_i3rab" and (
             (r["tag"] in TAG_PARTICLE and r["type"] in ("Stem", "Prefix")) or (r["type"] == "Stem" and r["inv"] and r["inv"] != "DEF_ART") or
             (is_pron(r["tag"]) and r["inv"] in PRON_INV)))]   # rows without a role: what is known (kind, case)
    stats = [r for r in rows if r["inv"] and r["inv"] != "DEF_ART"]
    lines, si = [], 0
    for u in units:
        want_pron = is_pron(u["tag"]) or u["role"] in ("AGNT", "OBJ", "PREP_OBJ", "GEN_CONS") and u["type"] == "Suffix"
        st = None
        for j in range(si, len(stats)):
            s = stats[j]
            ok = (s["inv"] in PRON_INV) if want_pron else (s["inv"] != "JONT_PRON")
            if ok:
                st, si = s, j + 1
                break
        if u["type"] == "Suffix" and u["role"] in ("AGNT", "OBJ", "PREP_OBJ", "GEN_CONS", "PASS_SUBJ", "SUBJ_COP_V", "SUBJ_COP_PART") and not st:
            st = {"inv": "JONT_PRON", "case": ROLE_CASE.get(u["role"], ""), "mark": ""}
        txt = unit_text(u, st)
        if not txt:
            continue
        if u["seg"] in ("None", "(null)", ""):
            label = stem_label if u["type"] == "Stem" else ""
        elif u["type"] == "Suffix":
            label = SUFFIX_NAME.get(u["seg"], u["seg"])
        elif u["type"] == "Prefix":
            label = PREFIX_NAME.get(u["seg"], u["seg"])
        else:
            label = stem_label
        lines.append((label, txt))
    for r in rows:                                   # the sentence / phrase this word heads
        if r["phrase"] == "NON_GOV_REL_CLS":
            lines.append(("", "والجملة صلة الموصول لا محل لها من الإعراب"))
        elif r["phrase"] in SENT and r["func"] in FUNC:
            f, m = FUNC[r["func"]]
            lines.append(("", "و" + SENT[r["phrase"]] + " في محل " + (m + " " if m else "") + f))
    if len(lines) == 1:
        return [lines[0][1]]
    out = []
    for l, t in lines:
        x = (l + ": " if l else "") + t
        if x not in out:
            out.append(x)
    return out


# ---------------------------------------------------------------- reading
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


def skel(w):
    w = re.sub(r"[ً-ٰٟۖ-ۭـءاآأإٱىیيئوؤ ]", "", w)
    return w.replace("ة", "ه").replace("ۃ", "ه")


def align(app, units):
    """app: list of words; units: list of (text, rows). Returns, per app word, a list of row lists."""
    n, m = len(app), len(units)
    INF = 1e9
    cost = [[INF] * (m + 1) for _ in range(n + 1)]
    back = {}
    cost[0][0] = 0
    sim = lambda a, b: 1 - difflib.SequenceMatcher(None, skel(a), skel(b)).ratio()
    for i in range(n + 1):
        for j in range(m + 1):
            c = cost[i][j]
            if c >= INF:
                continue
            for di, dj in ((1, 1), (1, 2), (2, 1), (1, 3)):
                if i + di > n or j + dj > m:
                    continue
                a = "".join(app[i:i + di])
                b = "".join(u[0] for u in units[j:j + dj])
                v = c + sim(a, b) + (0.05 if (di, dj) != (1, 1) else 0)
                if v < cost[i + di][j + dj]:
                    cost[i + di][j + dj] = v
                    back[(i + di, j + dj)] = (i, j, di, dj)
    out, i, j = [None] * n, n, m
    while i or j:
        pi, pj, di, dj = back[(i, j)]
        rows = [u[1] for u in units[pj:pj + dj]]
        if di == 2 and dj == 1 and len(rows[0]) > 1:  # بَعْدَمَا → بَعْدَ + مَا: split its parts between the two words
            R = rows[0]
            best = min(range(1, len(R)), key=lambda k: sim(app[pi], "".join(r["seg"] for r in R[:k])) +
                                                       sim(app[pi + 1], "".join(r["seg"] for r in R[k:])))
            out[pi], out[pi + 1] = [R[:best]], [R[best:]]
        else:
            for k in range(di):                      # otherwise both words show it
                out[pi + k] = rows
        i, j = pi, pj
    return out


def main(src, pages, out):
    app = read_pages(pages)
    rows = collections.defaultdict(list)             # (s,a) -> rows
    for k, line in enumerate(open(src, encoding="utf-8")):
        f = line.rstrip("\r\n").split("\t")
        if k == 0 or len(f) < 18:
            continue
        rows[(int(f[1]), int(f[2]))].append({
            "w": int(f[3]), "word": f[5], "plain": f[6], "seg": f[7], "tag": f[8], "type": f[9],
            "inv": f[11], "role": f[12], "cons": f[13], "case": f[14], "mark": f[15],
            "phrase": f[16], "func": f[17] if len(f) > 17 else ""})

    T, ti, A = [], {}, []
    odd = 0
    for (s, a) in sorted(app):
        R = rows[(s, a)]
        words = collections.OrderedDict()
        for r in R:
            words.setdefault(r["w"], []).append(r)
        aw = app[(s, a)]
        if len(words) == len(aw):
            per = [[w] for w in words.values()]
        else:                                        # split MASAQ words at a change of their plain text (حيث|ما)
            subs = []
            for w in words.values():
                cur = None
                for r in w:
                    if cur is None or (r["plain"] != cur[0] and r["type"] != "Other_i3rab"):
                        cur = [r["plain"], []]
                        subs.append(cur)
                    cur[1].append(r)
            if len(subs) == len(aw):
                per = [[x[1]] for x in subs]
            else:
                per = align(aw, [(x[0], x[1]) for x in subs])
            odd += 1
            shown = []
            for i in range(len(aw)):
                plains = []
                for g in per[i] or []:
                    for r in g:
                        if r["plain"] not in plains:
                            plains.append(r["plain"])
                shown.append("%s=%s" % (aw[i], "+".join(plains) or "?"))
            print("%d:%d %s" % (s, a, " | ".join(shown)))
        enc = []
        for wi, groups in enumerate(per):
            lines = []
            for g in groups or []:
                lines += word_irab(g, aw[wi])
            txt = "\n".join(lines)
            if not txt:
                enc.append("")
                continue
            if txt not in ti:
                ti[txt] = len(T)
                T.append(txt)
            enc.append(base36(ti[txt]))
        while len(A) < s:
            A.append([])
        A[s - 1].append(" ".join(enc))
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("// I'rab of every word. MASAQ: Morphologically-Analyzed and Syntactically-Annotated Quran dataset\n")
        fh.write("// (Sawalha et al., data.mendeley.com/datasets/9yvrzxktmr, CC BY 4.0), turned into sentences by tools/make_irab.py.\n")
        fh.write("var IRAB=" + json.dumps({"T": T, "A": A}, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print("ayahs %d, distinct texts %d, realigned ayahs %d" % (sum(map(len, A)), len(T), odd))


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
