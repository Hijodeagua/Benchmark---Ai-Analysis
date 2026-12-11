"""American spelling throughout: the reports, the figure text, the README, the progress page,
and the sources that generate them. A fixed list of British forms, so every failure is a real one."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def alt(words: str) -> str:
    return "|".join(words.split())


OUR = alt("col fav behavi neighb hon lab flav rum hum harb vig rig endeav od arm vap tum savi sav cand parl ferv ranc splend val clam succ")
ISE = alt(
    "organ recogn summar standard normal general real minim maxim optim character penal priorit categor visual initial "
    "parameter parametr regular stabil util critic apolog special formal central random harmon memor capital digit final "
    "item local modern neutral personal polar popular rational symbol synchron theor token vector serial quant discret "
    "linear marginal factor custom author equal familiar material mobil monet public scrutin sympath anonym binar "
    "dichotom contextual conceptual external internal global ideal individual institutional liberal mechan emphas "
    "hypothes synthes"
)
LL = alt(
    "modell labell travell cancell levell signall totall fuell channell counsell diall tunnell pencill initiall equall "
    "quarrell jewell marvell funnell panell rivall shovell spirall swivell unravell libell parcell pedall grovell "
    "chisell duell bevell"
)
MEDICAL = alt("anaem anaesth haemo haemat paediatr oestr foet diarrhoea leukaem encyclopaed oesophag orthopaed gynaecolog aetiolog oedema coeliac caesium faec")
WHOLE = alt(
    "grey greys greyed greyer greyish greyscale whilst amongst learnt spelt dreamt leant spoilt judgement judgements "
    "acknowledgement acknowledgements ageing maths fulfil fulfils fulfilment enrol enrols enrolment skilful skilfully "
    "wilful wilfully instalment instalments distil instil appal enthral cheque cheques tyre tyres kerb kerbs aluminium "
    "storey storeys speciality specialities cosy jewellery marvellous woollen counsellor counsellors pyjamas aeroplane "
    "aeroplanes programme programmes analogue analogues pretence pretences litre litres fibre fibres theatre theatres "
    "calibre sombre spectre spectres lustre meagre sabre sabres"
)
BRITISH = re.compile(
    rf"""(?ix)(?<![a-z])(?:
        [a-z]*(?:{OUR})our[a-z]*
      | [a-z]*(?:{ISE})is(?:e|ed|es|ing|er|ers|ation|ations|able)
      | [a-z]*(?:anal|paral|catal|hydrol)ys(?:e|ed|ing|er|ers)
      | [a-z]*(?:{LL})(?:ed|ing|er|ers)
      | [a-z]*(?:{MEDICAL})[a-z]*
      | [a-z]*centr(?:e|es|ed|ing)
      | (?:kilo|centi|milli|micro|nano)?metres?
      | [a-z]*(?:sceptic|artefact|manoeuvr|plough|sulph|mould|smoulder|draught)[a-z]*
      | (?:catalogu|defenc|offenc|licenc|practis|orientat|focuss|biass|enquir)(?:e|es|ed|ing|y|ies|eless)
      | (?:{WHOLE})
      | per\ cent
    )(?![a-z])"""
)


def british(text: str) -> list[str]:
    # identifiers join words with underscores; split them so each part is checked
    return sorted({m.group(0).lower() for m in BRITISH.finditer(text.replace("_", " "))})


def figure_text(svg: Path) -> str:
    # matplotlib draws text as paths and keeps each string in a comment beside them
    return "\n".join(re.findall(r"<!--(.*?)-->", svg.read_text(), flags=re.S))


def keys(node) -> list[str]:
    if isinstance(node, dict):
        return [k for key, value in node.items() for k in [key, *keys(value)]]
    if isinstance(node, list):
        return [k for value in node for k in keys(value)]
    return []


def offenders(texts: dict[str, str]) -> dict[str, list[str]]:
    return {name: found for name, text in texts.items() if (found := british(text))}


def test_detector_flags_british_forms_and_passes_american_ones():
    uk = ("organisation favourable neighbouring colour grey modelled centre analyse judgement programme whilst travelling "
          "licence emphasise catalogue behaviour standardised kilometre sceptical labelled rows_modelled Colour")
    for word in uk.split():
        assert british(word), word
    assert british("89 per cent")
    us = ("organization favorable neighboring color gray modeled center analyze analyses analysis emphasis noise otherwise "
          "pairwise pointwise precise promise raised rises characteristic optimistic realistic criticism organism mechanism "
          "specialist equally totally initially controlled installed called smaller excelled four hours source contour "
          "license orientation parameter meter centered percent exercise supervised improvisation finalist fitted")
    assert british(us) == []


def test_published_text_uses_american_spelling():
    svgs = sorted((ROOT / "reports" / "figures").glob("*.svg"))
    figures = {str(p.relative_to(ROOT)): figure_text(p) for p in svgs}
    assert len(svgs) == 4 and all(len(t) > 100 for t in figures.values())  # the figure text is really being read
    pages = [ROOT / "README.md", *sorted((ROOT / "reports").glob("*.md")), *(ROOT / "docs" / n for n in ("index.html", "status.json", "open_questions.json"))]
    texts = figures | {str(p.relative_to(ROOT)): p.read_text() for p in pages}
    assert offenders(texts) == {}


def test_sources_and_table_names_use_american_spelling():
    code = [ROOT / "Makefile", *sorted((ROOT / "src").glob("*.py")), *(p for p in sorted((ROOT / "tests").glob("*.*")) if p != Path(__file__).resolve())]
    texts = {str(p.relative_to(ROOT)): p.read_text() for p in code}
    # tables and results: column names and keys only, the rows hold model names from the data
    texts |= {str(p.relative_to(ROOT)): p.read_text().splitlines()[0] for p in sorted((ROOT / "reports" / "tables").glob("*.csv"))}
    texts["reports/results.json (keys)"] = " ".join(keys(json.loads((ROOT / "reports" / "results.json").read_text())))
    assert offenders(texts) == {}
