import difflib
import re
import time
import unicodedata
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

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
    r"পানি\s*নেই", r"পানি\s*আসে\s*না", r"no\s*water", r"line\s*dry", r"water\s*dry",
    r"pani\s*nei", r"pani\s*ashe\s*na",
]
_LOW_PRESSURE_PATTERNS = [
    r"চাপ.*কম", r"কম.*চাপ", r"low\s*pressure", r"trickle", r"pani\s*kom",
    r"shower\s*e\s*pani", r"pressure\s*kom", r"help.*water",
]
_BN_CHAR_RE = re.compile(r"[\u0980-\u09FF]")
_LATIN_BANGLISH_HINTS = {"pani", "kom", "matro", "nei", "ashe", "chhap", "beribadh"}


def _norm_text(text: str) -> str:
    s = unicodedata.normalize("NFKC", text or "").strip().lower()
    s = re.sub(r"[^\w\s\u0980-\u09FF-]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _detect_script_and_intent(text: str, declared_lang: str) -> Tuple[str, str]:
    norm = _norm_text(text)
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

    # Explicit negation-safe intent classification (handles "জলাবদ্ধতা না পানি নেই")
    if any(re.search(p, norm) for p in _NO_WATER_PATTERNS):
        intent = "no_water_outage"
    elif any(re.search(p, norm) for p in _LOW_PRESSURE_PATTERNS):
        intent = "low_pressure"
    else:
        intent = "general_water_issue"

    return detected_lang, intent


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
        # Prefer landmark field exact match if landmark specifically resolves one DMA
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
    Role 3: Citizen Reports Multilingual NLP, Gazetteer Resolution, and 2-Stage Deduplication.
    Returns per-DMA scores plus enriched deduplicated report cluster metadata and unresolved review items.
    """
    t0 = time.perf_counter()
    known_dmas = {d["dma_id"] for d in dma_master}

    enriched: List[Dict[str, Any]] = []
    for r in sorted(reports, key=lambda x: (x["ts"], x["report_id"])):
        det_lang, intent = _detect_script_and_intent(r["text"], r["language"])
        resolved_dma, res_method, needs_loc_review = _resolve_dma(r, gazetteer, known_dmas)
        enriched.append(
            {
                **r,
                "detected_language": det_lang,
                "detected_intent": intent,
                "resolved_dma_id": resolved_dma,
                "resolution_method": res_method,
                "needs_location_review": needs_loc_review,
                "norm_text": _norm_text(r["text"]),
                "channel_weight": _CHANNEL_CREDIBILITY.get(r["channel"], 0.6),
                "is_duplicate": False,
                "cluster_root_id": r["report_id"],
                "dedup_reason": "independent_cluster_root",
            }
        )

    # Precompute TF-IDF char n-gram cosine similarity across all reports
    if len(enriched) >= 2:
        corpus = [f"{r['norm_text']} {r['detected_intent']} {_norm_text(r.get('landmark') or '')}" for r in enriched]
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=1)
        mat = vec.fit_transform(corpus)
        sim_matrix = cosine_similarity(mat)
    else:
        sim_matrix = np.ones((len(enriched), len(enriched)))

    by_id = {r["report_id"]: idx for idx, r in enumerate(enriched)}

    # Stage 1 + Stage 2 Deduplication
    for i, rep in enumerate(enriched):
        # Stage 1: Explicit duplicate_of reference
        dup_of = rep.get("duplicate_of")
        if dup_of and dup_of in by_id:
            root_idx = by_id[dup_of]
            rep["is_duplicate"] = True
            rep["cluster_root_id"] = enriched[root_idx]["cluster_root_id"]
            rep["dedup_reason"] = f"explicit_duplicate_of:{dup_of}"
            continue

        # Stage 2: Text/intent similarity + 30-min window + same DMA clustering
        t_i = _parse_ts(rep["ts"])
        for j in range(i):
            other = enriched[j]
            if other["is_duplicate"]:
                continue
            if rep["resolved_dma_id"] is None or rep["resolved_dma_id"] != other["resolved_dma_id"]:
                continue
            dt_min = abs((t_i - _parse_ts(other["ts"])).total_seconds()) / 60.0
            if dt_min > 30.0:
                continue
            sim = float(sim_matrix[i, j])
            same_intent = rep["detected_intent"] == other["detected_intent"]
            both_social = rep["channel"] == "social" and other["channel"] == "social"
            # Cluster high text overlap OR repeated viral social bursts within 20 min on same DMA
            if sim >= 0.42 or (both_social and dt_min <= 20.0 and (same_intent or sim >= 0.25)):
                rep["is_duplicate"] = True
                rep["cluster_root_id"] = other["cluster_root_id"]
                rep["dedup_reason"] = f"nlp_time_cluster(sim={sim:.2f}, dt={dt_min:.0f}m)"
                break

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

        # Effective credibility score: roots get full channel weight; duplicates get damped 0.12 corroboration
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

        if raw_count == 0:
            score = 0.0
            summary = "No citizen reports linked to this DMA"
        else:
            # Non-linear saturation so viral social bursts cannot dominate physical telemetry unboundedly
            score = min(84.0, 22.0 + effective_count * 14.5 + min(14.0, dup_count * 2.2))
            if is_burst and social_share >= 0.6:
                summary = (
                    f"Burst alert: {raw_count} raw reports deduped to {unique_count} independent "
                    f"({dup_count} duplicates, {int(social_share * 100)}% social)"
                )
            else:
                summary = (
                    f"{raw_count} raw / {unique_count} unique report(s) "
                    f"({', '.join(f'{k}:{v}' for k, v in sorted(channels.items()))})"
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
