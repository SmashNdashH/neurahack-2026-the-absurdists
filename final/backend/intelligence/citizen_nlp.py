import difflib
import re
import time
import unicodedata
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import Pipeline

from ..observability import metrics

_CHANNEL_CREDIBILITY = {
    "call_center": 1.0,
    "ward_booth": 1.0,
    "app": 0.85,
    "social": 0.55,
}

# Ambiguous broad area tokens that map to multiple DMAs and must be flagged rather than guessed
_AMBIGUOUS_ONLY_TOKENS = {"mirpur", "মিরপুর"}

_NO_WATER_PATTERNS = [
    r"পানি\s*নেই", r"পানি\s*আসে\s*না", r"পানি\s*নাই", r"no\s*water", r"line\s*dry", r"water\s*dry",
    r"pani\s*nei", r"pani\s*nai", r"pani\s*ashe\s*na", r"shokal\s*theke\s*pani\s*nei",
]
_LOW_PRESSURE_PATTERNS = [
    r"চাপ.*কম", r"কম.*চাপ", r"low\s*pressure", r"trickle", r"pani\s*kom",
    r"shower\s*e\s*pani", r"pressure\s*kom", r"help.*water", r"chhap\s*kom",
]
_LEAK_PATTERNS = [
    r"pipe\s*(burst|leak|fat)", r"পাইপ\s*ফেটে", r"রাস্তায়\s*পানি", r"rasta.*pani\s*jome",
    r"water\s*gushing", r"leak\s*on\s*road",
]
_BN_CHAR_RE = re.compile(r"[\u0980-\u09FF]")
_LATIN_BANGLISH_HINTS = {"pani", "kom", "matro", "nei", "nai", "ashe", "chhap", "beribadh", "shokal", "rasta"}

# Cross-lingual canonical lexicon to align Banglish, Bangla, and English complaints in vector space
_CANONICAL_LEXICON = [
    (r"পানি\s*নেই|পানি\s*নাই|পানি\s*আসে\s*না|pani\s*nei|pani\s*nai|pani\s*ashe\s*na", "no_water_supply"),
    (r"চাপ\s*খুব\s*কম|পানির\s*চাপ\s*কম|চাপ\s*কম|chhap\s*kom|pressure\s*kom|pani\s*kom", "low_water_pressure"),
    (r"জলাবদ্ধতা\s*না|jolaboddhota\s*na", "not_waterlogging"),
    (r"পাইপ\s*ফেটে|pipe\s*burst|pipe\s*fete", "visible_pipe_burst"),
    (r"বেরিবাঁধ|beribadh", "beribadh"),
    (r"ধানমন্ডি|dhanmondi", "dhanmondi"),
    (r"মিরপুর|mirpur", "mirpur"),
    (r"পল্লবী|pallabi", "pallabi"),
    (r"যাত্রাবাড়ী|যাত্রাবাড়ি|jatrabari", "jatrabari"),
]


def _norm_text(text: str) -> str:
    s = unicodedata.normalize("NFKC", text or "").strip().lower()
    s = re.sub(r"[^\w\s\u0980-\u09FF-]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _canonicalize_crosslingual(text: str) -> str:
    norm = _norm_text(text)
    enriched = norm
    for pat, token in _CANONICAL_LEXICON:
        if re.search(pat, norm):
            enriched = f"{enriched} {token}"
    return enriched


def _build_multilingual_intent_classifier() -> Pipeline:
    """
    Lightweight CPU multilingual intent classifier (TF-IDF char_wb + LogisticRegression)
    trained on domain-curated Dhaka utility complaint utterances in English, Bangla, and Banglish.
    Strictly independent of Data_Pack ground_truth_tag.
    """
    train_texts = [
        # no_water_outage
        "no water since morning line completely dry",
        "water supply stopped no water in building",
        "সকাল থেকে পানি নেই লাইন একদম শুকনা",
        "জলাবদ্ধতা না পানি নেই বাসায়",
        "pani nei shokal theke tank khali",
        "pani ashe na line dry since night",
        "বাসায় একদম পানি আসছে না",
        "no water outage in block a",
        # low_pressure
        "very low pressure only a trickle on 2nd floor",
        "shower e pani kom matro fotay fotay",
        "পানির চাপ খুব কম উপরে পানি ওঠে না",
        "pressure kom pani ashe kintu khub aste",
        "chhap kom morning supply weak trickle",
        "low water pressure near hospital road",
        "পানি খুব অল্প চাপে আসছে",
        "weak flow low pressure in lane",
        # visible_leak_or_burst
        "water gushing from broken road main pipe burst",
        "রাস্তায় পাইপ ফেটে পানি বের হচ্ছে",
        "rasta diye pani ber hocche pipe leak",
        "visible street leak near junction valve",
        "broken distribution main flooding road edge",
        # general_water_issue
        "need assistance with water connection billing question",
        "water quality looks slightly cloudy today",
        "পানির লাইনের সময়সূচী জানতে চাই",
        "supply timing changed today please check",
        "help with municipal water line query",
    ]
    train_labels = (
        ["no_water_outage"] * 8
        + ["low_pressure"] * 8
        + ["visible_leak_or_burst"] * 5
        + ["general_water_issue"] * 5
    )
    canon = [_canonicalize_crosslingual(t) for t in train_texts]
    clf = Pipeline(
        [
            ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)),
            ("lr", LogisticRegression(C=3.0, max_iter=500, random_state=42)),
        ]
    )
    clf.fit(canon, train_labels)
    return clf


_INTENT_CLF = _build_multilingual_intent_classifier()


def _detect_script_and_intent(text: str, declared_lang: str) -> Tuple[str, str, float]:
    norm = _norm_text(text)
    canon = _canonicalize_crosslingual(text)
    has_bn = bool(_BN_CHAR_RE.search(norm))
    tokens = set(norm.split())
    has_banglish = bool(tokens & _LATIN_BANGLISH_HINTS)

    if has_bn and any(c.isascii() and c.isalpha() for c in norm):
        detected_lang = "mixed"
    elif has_bn:
        detected_lang = "bn"
    elif has_banglish:
        detected_lang = "banglish"
    else:
        detected_lang = declared_lang or "en"

    # Statistical ML intent prediction with calibrated probability
    probs = _INTENT_CLF.predict_proba([canon])[0]
    classes = list(_INTENT_CLF.classes_)
    best_idx = int(np.argmax(probs))
    ml_intent = str(classes[best_idx])
    ml_conf = float(probs[best_idx])

    # Explicit negation-safe guard (handles "জলাবদ্ধতা না পানি নেই" cleanly)
    if any(re.search(p, norm) for p in _NO_WATER_PATTERNS):
        intent = "no_water_outage"
        conf = max(ml_conf, 0.88)
    elif any(re.search(p, norm) for p in _LEAK_PATTERNS):
        intent = "visible_leak_or_burst"
        conf = max(ml_conf, 0.85)
    elif any(re.search(p, norm) for p in _LOW_PRESSURE_PATTERNS):
        intent = "low_pressure"
        conf = max(ml_conf, 0.84)
    else:
        intent = ml_intent if ml_conf >= 0.45 else "general_water_issue"
        conf = ml_conf

    return detected_lang, intent, round(conf, 3)


def _resolve_dma(
    report: Dict[str, Any],
    gazetteer: List[Dict[str, Any]],
    known_dmas: set,
) -> Tuple[str | None, str, bool]:
    hint = report.get("dma_id_hint")
    if hint and hint in known_dmas:
        return hint, "dma_id_hint", False

    lm_norm = _norm_text(report.get("landmark") or "")
    txt_norm = _norm_text(report.get("text") or "")
    combined = f"{lm_norm} {txt_norm}".strip()

    # Guard explicitly documented ambiguous bare area names (e.g. "Mirpur" alone)
    if lm_norm in _AMBIGUOUS_ONLY_TOKENS and not re.search(r"(10|12|১০|১২|pallabi|পল্লবী)", txt_norm):
        return None, "ambiguous_landmark", True

    # Build alias lookup sorted longest-first to avoid short prefix false matches
    alias_entries: List[Tuple[str, str]] = []
    for g in gazetteer:
        aliases = [g["landmark"]] + [a.strip() for a in g["aliases"].split("|") if a.strip()]
        for a in aliases:
            a_norm = _norm_text(a)
            if a_norm:
                alias_entries.append((a_norm, g["dma_id"]))
    alias_entries.sort(key=lambda x: len(x[0]), reverse=True)

    matched_dmas = set()
    best_dma = None
    for alias, dma_id in alias_entries:
        if alias in combined:
            if best_dma is None:
                best_dma = dma_id
            matched_dmas.add(dma_id)

    if len(matched_dmas) == 1 and best_dma:
        return best_dma, "gazetteer_exact", False
    if len(matched_dmas) > 1:
        lm_matches = {dma_id for alias, dma_id in alias_entries if lm_norm and alias in lm_norm}
        if len(lm_matches) == 1:
            return next(iter(lm_matches)), "gazetteer_landmark", False
        return None, "ambiguous_multiple_dmas", True

    # Fuzzy fallback against landmark aliases
    if lm_norm:
        all_aliases = [a for a, _ in alias_entries]
        close = difflib.get_close_matches(lm_norm, all_aliases, n=1, cutoff=0.80)
        if close:
            for a, d_id in alias_entries:
                if a == close[0]:
                    return d_id, "gazetteer_fuzzy", False

    return None, "unresolved_landmark", True


def _parse_ts(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(timezone.utc)


def evaluate_citizen_nlp(
    dma_master: List[Dict[str, Any]],
    reports: List[Dict[str, Any]],
    gazetteer: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Role 3: Citizen Reports Multilingual NLP, Gazetteer Resolution, and
    2-Stage Cosine-Graph Connected-Component Deduplication.
    """
    t0 = time.perf_counter()
    known_dmas = {d["dma_id"] for d in dma_master}

    enriched: List[Dict[str, Any]] = []
    for r in sorted(reports, key=lambda x: (x["ts"], x["report_id"])):
        det_lang, intent, intent_conf = _detect_script_and_intent(r["text"], r["language"])
        resolved_dma, res_method, needs_loc_review = _resolve_dma(r, gazetteer, known_dmas)
        enriched.append(
            {
                **r,
                "detected_language": det_lang,
                "detected_intent": intent,
                "intent_confidence": intent_conf,
                "resolved_dma_id": resolved_dma,
                "resolution_method": res_method,
                "needs_location_review": needs_loc_review,
                "norm_text": _canonicalize_crosslingual(r["text"]),
                "channel_weight": _CHANNEL_CREDIBILITY.get(r["channel"], 0.6),
                "is_duplicate": False,
                "cluster_root_id": r["report_id"],
                "dedup_reason": "independent_cluster_root",
            }
        )

    n_rep = len(enriched)
    if n_rep >= 2:
        corpus = [f"{r['norm_text']} {r['detected_intent']} {_norm_text(r.get('landmark') or '')}" for r in enriched]
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=1)
        mat = vec.fit_transform(corpus)
        sim_matrix = cosine_similarity(mat)
    else:
        sim_matrix = np.ones((n_rep, n_rep))

    by_id = {r["report_id"]: idx for idx, r in enumerate(enriched)}

    # Disjoint-set union for connected-component clustering (keeps earliest report as root)
    parent = list(range(n_rep))
    edge_reasons: Dict[int, str] = {}
    intra_edge_sims: Dict[str, List[float]] = {}

    def _find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def _union(child_idx: int, root_candidate_idx: int, reason: str, sim_val: float) -> None:
        ra, rb = _find(child_idx), _find(root_candidate_idx)
        if ra == rb:
            return
        # Always attach later index under earlier index so chronological root is preserved
        earlier, later = (ra, rb) if ra < rb else (rb, ra)
        parent[later] = earlier
        if later not in edge_reasons:
            edge_reasons[later] = reason
        dma_key = enriched[earlier].get("resolved_dma_id") or "_unresolved"
        intra_edge_sims.setdefault(dma_key, []).append(sim_val)

    # Stage 1: Explicit duplicate_of edges
    for i, rep in enumerate(enriched):
        dup_of = rep.get("duplicate_of")
        if dup_of and dup_of in by_id:
            j = by_id[dup_of]
            _union(i, j, f"explicit_duplicate_of:{dup_of}", float(sim_matrix[i, j]))

    # Stage 2: Similarity-graph edges (same DMA + 30 min window)
    for i in range(n_rep):
        rep = enriched[i]
        if rep["resolved_dma_id"] is None:
            continue
        t_i = _parse_ts(rep["ts"])
        for j in range(i):
            other = enriched[j]
            if rep["resolved_dma_id"] != other["resolved_dma_id"]:
                continue
            dt_min = abs((t_i - _parse_ts(other["ts"])).total_seconds()) / 60.0
            if dt_min > 30.0:
                continue
            sim = float(sim_matrix[i, j])
            same_intent = rep["detected_intent"] == other["detected_intent"]
            both_social = rep["channel"] == "social" and other["channel"] == "social"
            if sim >= 0.40 or (both_social and dt_min <= 20.0 and (same_intent or sim >= 0.22)):
                _union(i, j, f"cosine_graph_cluster(sim={sim:.2f}, dt={dt_min:.0f}m)", sim)

    # Assign final connected-component roots
    for i, rep in enumerate(enriched):
        root_idx = _find(i)
        if root_idx != i:
            rep["is_duplicate"] = True
            rep["cluster_root_id"] = enriched[root_idx]["report_id"]
            rep["dedup_reason"] = edge_reasons.get(i, f"connected_component:{enriched[root_idx]['report_id']}")

    # Aggregate per DMA
    per_dma: Dict[str, Dict[str, Any]] = {}
    unresolved = [r for r in enriched if r["needs_location_review"]]

    for dma in dma_master:
        dma_id = dma["dma_id"]
        dma_reps = [r for r in enriched if r["resolved_dma_id"] == dma_id]
        raw_count = len(dma_reps)
        roots = [r for r in dma_reps if not r["is_duplicate"]]
        unique_count = len(roots)
        dup_count = raw_count - unique_count

        effective_count = 0.0
        channels: Dict[str, int] = {}
        for r in dma_reps:
            channels[r["channel"]] = channels.get(r["channel"], 0) + 1
            if not r["is_duplicate"]:
                effective_count += r["channel_weight"]
            else:
                effective_count += r["channel_weight"] * 0.12

        is_burst = raw_count >= 5 or (raw_count >= 4 and dup_count >= 2)
        social_share = channels.get("social", 0) / max(1, raw_count)
        mean_intent_conf = round(float(np.mean([r["intent_confidence"] for r in dma_reps])), 3) if dma_reps else 0.0
        sims = intra_edge_sims.get(dma_id, [])
        cluster_cohesion = round(float(np.mean(sims)), 3) if sims else 1.0

        if raw_count == 0:
            score = 0.0
            summary = "No citizen reports linked to this DMA"
        else:
            score = min(84.0, 22.0 + effective_count * 14.5 + min(14.0, dup_count * 2.2))
            if is_burst and social_share >= 0.6:
                summary = (
                    f"Burst alert: {raw_count} raw reports clustered to {unique_count} independent "
                    f"({dup_count} duplicates, {int(social_share * 100)}% social, cohesion={cluster_cohesion:.2f})"
                )
            else:
                summary = (
                    f"{raw_count} raw / {unique_count} unique report(s) "
                    f"({', '.join(f'{k}:{v}' for k, v in sorted(channels.items()))}; intent conf {mean_intent_conf:.0%})"
                )

        per_dma[dma_id] = {
            "score": round(score, 1),
            "available": True,
            "summary": summary,
            "signals": {
                "raw_report_count": raw_count,
                "unique_cluster_count": unique_count,
                "duplicate_count": dup_count,
                "effective_credibility_count": round(effective_count, 2),
                "is_burst": is_burst,
                "social_share": round(social_share, 2),
                "cluster_cohesion_score": cluster_cohesion,
                "mean_intent_confidence": mean_intent_conf,
                "nlp_model": "Tfidf(char_wb)+LogisticRegression+CosineGraph",
                "channels": channels,
                "reports": [
                    {
                        "report_id": r["report_id"],
                        "ts": r["ts"],
                        "channel": r["channel"],
                        "text": r["text"],
                        "declared_language": r["language"],
                        "detected_language": r["detected_language"],
                        "detected_intent": r["detected_intent"],
                        "intent_confidence": r["intent_confidence"],
                        "landmark": r["landmark"],
                        "resolution_method": r["resolution_method"],
                        "is_duplicate": r["is_duplicate"],
                        "cluster_root_id": r["cluster_root_id"],
                        "dedup_reason": r["dedup_reason"],
                    }
                    for r in dma_reps
                ],
            },
        }

    metrics.record_role_latency("citizen_nlp", (time.perf_counter() - t0) * 1000.0)
    return {"per_dma": per_dma, "unresolved_reports": unresolved}
