# Hafizi Imdadia Quran (15 lines) – text version

A text (not scanned) version of the 15-line Hafezi Quran of Emdadia Library, Bangladesh.
Every page has the same lines as the print: each line starts and ends on the same word.

Open `index.html` in a browser. Nothing needs to be installed.

## What is in it

- All 610 pages, 15 lines each, with the print's page breaks and line breaks.
- The two opening pages (Fatiha, start of Baqarah): heading, bismillah line and 7 lines.
- Surah headings with ayat and ruku counts, ruku marks, sajdah marks, waqf signs.
- Juz start (heavier, larger first line) and the quarter, half and three-quarter marks of each juz in the margin.
- Mutashabihat (repeated phrases) in colour, with cross-references in the margin.
- Tap a word: its Bangla meaning, and below it the Bangla meaning of the ayah (a long ayah shows its first lines; tap for all).
  Tabs under them, for those who want more: শব্দে শব্দে (the ayah word by word), তাহকীক, কুরআনে ব্যবহার and English
  (Saheeh International, with footnotes). Each tap starts with the tabs closed. An ayah circle shows the ayah's meaning.
  Bangla: Muhiuddin Khan. With বাংলা switched off in Settings, English is shown first.
- Word tahqiq (শব্দ বিশ্লেষণ), in the তাহকীক and কুরআনে ব্যবহার tabs, with Arabic and Bangla grammar terms:
  - the parts of the word (prefixes, stem, suffixes), its root, lemma, kind, sigha, bab and definiteness;
  - its i'rab (الإعراب) as Arabic sentences, part by part, e.g. «فعل ماض مبني على السكون» / «نا: ضمير متصل مبني على السكون في محل رفع فاعل»;
  - every place the same root is used in the Quran, grouped by form, with surah:ayah and the page and line of this print.
    Tapping a place opens that page and shows that word, and the back button returns.
  It can be switched off in Settings.
- Font: Al Qalam Quran Majeed 4. Another font can be chosen or uploaded from the toolbar.

On a phone (or any narrow or low screen): one page at a time, a compact top bar, the popup as a sheet at the bottom
of the screen, and swiping to turn pages (swipe right for the next page, as in a mushaf).

Page numbers: the box in the toolbar counts from 1; the number printed in the page header is one higher, as in the print.

## Files

| Path | Content |
| --- | --- |
| `index.html` | the app |
| `data/pages.js` | Quran text and waqf signs (Indo-Pak script) |
| `data/imdadia_lines.js` | the line structure read from the print |
| `data/imdadia_fixes.js` | manual corrections to that structure, made page by page against the print |
| `data/imdadia_marks.js` | quarter / half / three-quarter marks of each juz |
| `data/hafizi_imdadia_structure_final.csv` | the final structure: one row per printed line with its first word, last word and all words |
| `data/hafizi_imdadia_structure_final.js` | the same final structure for programs |
| `data/tr_*.js`, `data/wbw_*.js`, `data/fn_*.js` | translations, word meanings, footnotes |
| `data/irab.js` | the i'rab of every word as Arabic sentences (loaded the first time a word is tapped) |
| `data/morph.js` | word tahqiq: parts, root, lemma and grammar of every word (loaded the first time a word is tapped) |
| `fonts/` | fonts used by the app |
| `tools/` | the scripts that read the line structure from the scan and build the app (kept for reference; they expect the original working folder) |

## How the line structure was made

Each ruled line of the scanned print was read by OCR, and the known Quran text was cut into those lines
so that every line matches what was read there. Only the positions of the line breaks come from the scan;
the text itself always comes from `data/pages.js`. All pages flagged as uncertain were then checked by eye
against the print and corrected.

Known limits: the three-quarter marks of juz 10, 17 and 19 use the standard positions because they were not
found in the scan; where the print leaves a lone "و" at the end of a line, the app keeps it with its word on the next line.

## Sources

- Text and waqf signs: Quranic Universal Library (QUL), Indo-Pak script.
- Translations: English – Saheeh International (QuranEnc.com); Bangla – Maulana Muhiuddin Khan, from Tanzil.net (tanzil.net/trans, text unchanged).
- Word meanings: English – Quran.com; Bangla – Greentech Apps Foundation / QuranWBW.
- Word tahqiq: Quranic Arabic Corpus Morphology v0.4 (corpus.quran.com, University of Leeds, GNU GPL), in the corrected
  version of github.com/mustafa0x/quran-morphology. `tools/make_morph.py` builds `data/morph.js` from its
  `quran-morphology.txt`; where the corpus writes بَعْدَمَا as one word (2:181, 8:6, 13:37) it is split as in this text.
- I'rab: MASAQ – Morphologically-Analyzed and Syntactically-Annotated Quran dataset (Sawalha et al.,
  data.mendeley.com/datasets/9yvrzxktmr, CC BY 4.0). `tools/make_irab.py` turns its roles, case and case markers into
  Arabic i'rab sentences in `data/irab.js` (changed from the original: only the wording is generated). The words of the
  22 ayahs where MASAQ divides words differently are matched by their letters. 76 words have no i'rab in MASAQ;
  for about 360 others MASAQ gives no role, and only the kind and case are shown.
- Line structure: Hafezi Quran, Emdadia Library (15 lines).
