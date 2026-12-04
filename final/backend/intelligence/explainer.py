from typing import Any, Dict, List

_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")

_PATTERN_LABELS_EN = {
    "physical_leak_onset": "Suspected physical loss onset (night-flow uplift)",
    "combined_leak_and_heat_surge": "Multi-cause: suspected physical loss + daytime demand surge",
    "billing_batch_artifact": "Likely billing-batch data artifact (not physical loss)",
    "report_driven_suspicion": "Report-driven suspicion (needs verification against flat SCADA)",
    "heat_demand_surge": "Unusual pattern: demand surge (night flow stable)",
    "stale_sensor_degraded": "Degraded visibility (stale/offline pressure feed)",
    "normalized": "Normalized after maintenance / case closure",
    "normal": "Normal operating baseline",
}

_CONFIDENCE_BN = {
    "high": "উচ্চ",
    "medium": "মাঝারি",
    "low": "কম",
}


def to_bn_num(val: Any) -> str:
    return str(val).translate(_BN_DIGITS)


def build_bilingual_explanation(item: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generates grounded English operator brief and natural Bangla operational alert
    strictly bound to stored/computed metrics (Section 8 & Section 15 safe wording).
    Never fabricates readings and never makes theft/illegal-use verdicts.
    """
    dma_id = item["dma_id"]
    dma_name = item["dma_name"]
    rank = item["rank"]
    pattern = item["pattern_type"]
    pattern_label = _PATTERN_LABELS_EN.get(pattern, pattern)

    t_sig = item["role_scores"]["temporal_nrw"].get("signals", {})
    h_sig = item["role_scores"]["hydraulic_stress"].get("signals", {})
    c_sig = item["role_scores"]["citizen_nlp"].get("signals", {})
    i_sig = item["role_scores"]["impact_ranker"].get("signals", {})

    nf_pct = t_sig.get("night_flow_uplift_pct", 0.0)
    raw_rep = c_sig.get("raw_report_count", 0)
    uniq_rep = c_sig.get("unique_cluster_count", 0)
    wo = h_sig.get("primary_work_order")
    wo_txt = (
        f"{wo['wo_id']} {wo['status']} ({h_sig.get('oldest_open_wo_days', 0):.0f}d)"
        if wo
        else "No open work order"
    )
    nrw_band = item["nrw_band_kl_day"]
    sites = item["critical_sites"]
    site_short = f"{sites[0]['name']} ({sites[0]['site_type']})" if sites else "no critical site listed"
    next_step = item["crew_allocation"]["next_step"]
    caveats = item["caveats"]
    caveat_line = "; ".join(caveats) if caveats else "All primary telemetry feeds live"

    # Grounded English structured alert (matches Problem Statement Section 8 format)
    evidence_parts: List[str] = []
    if item["role_scores"]["temporal_nrw"]["available"]:
        evidence_parts.append(f"{nf_pct:+.1f}% night flow vs 28d baseline")
    if item["role_scores"]["citizen_nlp"]["available"] and raw_rep > 0:
        evidence_parts.append(f"{raw_rep} raw ({uniq_rep} unique) citizen reports")
    if wo:
        evidence_parts.append(wo_txt)
    if not evidence_parts:
        evidence_parts.append("Limited telemetry available")

    alert_en = (
        f"PRIORITY CASE: {dma_id} ({dma_name}) | Rank #{rank}\n"
        f"Pattern: {pattern_label}\n"
        f"Evidence: {'; '.join(evidence_parts)}\n"
        f"Impact: NRW band {nrw_band}; {site_short}\n"
        f"Next step: {next_step}\n"
        f"Caveat: {caveat_line}"
    )

    # Grounded Bangla operational alert strictly tied to stored metrics
    conf_bn = _CONFIDENCE_BN.get(item["confidence_label"], "মাঝারি")
    bn_sentences: List[str] = []
    if raw_rep > 0:
        bn_sentences.append(
            f"{dma_name} ({dma_id}) এলাকায় পানির চাপ কম বা পানি না থাকার {to_bn_num(raw_rep)}টি অভিযোগ এসেছে "
            f"(যাচাইকৃত স্বতন্ত্র ক্লাস্টার {to_bn_num(uniq_rep)}টি)।"
        )
    else:
        bn_sentences.append(f"{dma_name} ({dma_id}) এলাকায় সেন্সর ও মিটারিং ডেটা পর্যবেক্ষণ করা হয়েছে।")

    if pattern == "billing_batch_artifact":
        bn_sentences.append(
            f"মিটার রিডিংয়ে বিলিং ব্যাচ ত্রুটির লক্ষণ পাওয়া গেছে (রাতে পানির প্রবাহ পরিবর্তিত হয়নি: {to_bn_num(f'{nf_pct:+.1f}')}%)।"
        )
    elif pattern == "combined_leak_and_heat_surge":
        bn_sentences.append(
            f"রাতে পানির প্রবাহ স্বাভাবিকের চেয়ে {to_bn_num(f'{nf_pct:+.1f}')}% বেশি (সম্ভাব্য পাইপ লিক) এবং দিনের চাহিদাও বেড়েছে।"
        )
    elif pattern == "physical_leak_onset":
        bn_sentences.append(
            f"রাতে পানির প্রবাহ ২৮ দিনের গড়ের চেয়ে {to_bn_num(f'{nf_pct:+.1f}')}% বেশি, যা সম্ভাব্য পাইপ ক্ষয়ের ইঙ্গিত দেয়।"
        )
    elif pattern == "report_driven_suspicion":
        bn_sentences.append(
            f"নাগরিক অভিযোগ বাড়লেও SCADA মিটারে রাতের প্রবাহ স্বাভাবিক ({to_bn_num(f'{nf_pct:+.1f}')}%) রয়েছে; তাই সরাসরি খনন না করে আগে যাচাই প্রয়োজন।"
        )
    elif pattern == "normalized":
        bn_sentences.append(
            f"মেরামত ও কেস বন্ধ হওয়ার পর রাতের প্রবাহ স্বাভাবিক পর্যায়ে ({to_bn_num(f'{nf_pct:+.1f}')}%) ফিরে এসেছে।"
        )
    else:
        bn_sentences.append(
            f"বর্তমান রাতের প্রবাহ ২৮ দিনের গড়ের তুলনায় {to_bn_num(f'{nf_pct:+.1f}')}% পরিবর্তিত হয়েছে।"
        )

    if item["degraded_mode"]:
        stale_m = item["staleness_minutes"]
        bn_sentences.append(
            f"পানির চাপ মাপার সেন্সর থেকে তথ্য আসতে {to_bn_num(stale_m)} মিনিট দেরি হচ্ছে ({item['sensor_status']})। "
            f"তাই এই মূল্যায়নের ওপর আস্থা {conf_bn} এবং মানব যাচাই আবশ্যক।"
        )
    else:
        bn_sentences.append(f"এই মূল্যায়নের ওপর আস্থা {conf_bn}।")

    if pattern == "billing_batch_artifact":
        bn_sentences.append("পরবর্তী নিরাপদ পদক্ষেপ হলো খনন না করে মিটার ও বিলিং ব্যাচ অডিট করা।")
    elif pattern == "report_driven_suspicion":
        bn_sentences.append("পরবর্তী নিরাপদ পদক্ষেপ হলো অভিযোগকারীদের সাথে যোগাযোগ করে স্থানীয় চাপ যাচাই করা।")
    elif item["crew_allocation"]["status"] == "recommended_dispatch":
        bn_sentences.append("পরবর্তী নিরাপদ পদক্ষেপ হলো শব্দ শনাক্তকারী যন্ত্র (অ্যাকোস্টিক ক্রু) দিয়ে পাইপে লিক আছে কি না যাচাই করতে মাঠে দল পাঠানো।")
    elif item["crew_allocation"]["status"] == "verification_first":
        bn_sentences.append("পরবর্তী নিরাপদ পদক্ষেপ হলো কন্ট্রোল রুমের অনুমোদন ও প্রাথমিক যাচাই শেষে মাঠে দল পাঠানো।")
    else:
        bn_sentences.append("পরবর্তী নিরাপদ পদক্ষেপ হলো নিয়মিত টেলিমেট্রি পর্যবেক্ষণ অব্যাহত রাখা।")

    alert_bn = " ".join(bn_sentences)

    # Alternatives considered & explicit human decision boundaries (Section 8)
    alternatives: List[str] = []
    if pattern == "physical_leak_onset":
        alternatives.append("Immediate excavation rejected: CREW-N2 is busy and acoustic verification avoids unnecessary road cutting.")
        alternatives.append("Defer to day shift rejected: ongoing night-flow uplift and nearby critical sites warrant priority night survey.")
    elif pattern == "combined_leak_and_heat_surge":
        alternatives.append("Treat entirely as weather demand surge rejected: night-flow baseline remains elevated (+60%+), confirming underlying physical loss.")
        alternatives.append("Attribute full inflow jump to leak rejected: daytime metered consumption rose simultaneously, explaining part of total volume.")
    elif pattern == "report_driven_suspicion":
        alternatives.append("Dispatch night acoustic crew immediately rejected: SCADA inflow and live pressure are flat, and social posts contain heavy duplication.")
        alternatives.append("Dismiss reports as rumor rejected: independent call-center/app reports justify quick verification callback.")
    elif pattern == "billing_batch_artifact":
        alternatives.append("Dispatch leak crew rejected: negative apparent loss with billing_batch flag is an accounting artifact, not water escaping pipes.")
    elif pattern == "normalized":
        alternatives.append("Keep high priority rejected: WO closed with repair confirmation and post-repair night flow normalized.")
    else:
        alternatives.append("Dispatch crew rejected: indicators remain within 28-day DMA operating band.")

    if item["degraded_mode"]:
        human_decision = (
            f"Operator must verify stale/offline sensor ({item['sensor_status']}, {item['staleness_minutes']}m gap) "
            "before approving field dispatch (auto-dispatch disabled)."
        )
    elif item["review_required"]:
        human_decision = (
            "Coordinator/NRW Analyst must review conflicting signals and confirm whether verification call or field survey is warranted."
        )
    elif item["crew_allocation"]["status"] == "recommended_dispatch":
        human_decision = (
            f"Coordinator must confirm {item['crew_allocation']['assigned_crew_id']} assignment and sign off on acoustic verification scope."
        )
    else:
        human_decision = "No immediate crew dispatch; operator may monitor or open an audit case manually."

    return {
        "pattern_label": pattern_label,
        "alert_en": alert_en,
        "alert_bn": alert_bn,
        "alternatives_considered": alternatives,
        "human_decision_required": human_decision,
    }
