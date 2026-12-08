import logging
import httpx
from typing import Any
from app.core.config import settings

logger = logging.getLogger("bloodlife.ai")

OLLAMA_BASE_URL = getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = getattr(settings, "OLLAMA_MODEL", "qwen3")

async def generate_ai_match_triage(
    blood_group: str,
    urgency: str,
    units_required: int,
    hospital_name: str,
    city: str,
    candidate_donors: list[dict[str, Any]]
) -> dict[str, Any]:
    """
    AI-powered donor matching and emergency triage powered by Qwen3 via Ollama.
    Falls back gracefully to deterministic clinical heuristic matching if Ollama is unavailable.
    """
    num_candidates = len(candidate_donors)

    # Heuristic baseline
    prioritized_candidates = sorted(
        candidate_donors,
        key=lambda d: (
            d.get("distance_km") is None,
            d.get("distance_km") or 999
        )
    )

    prompt = (
        f"You are the BloodLife AI Emergency Triage Coordinator powered by Qwen3. "
        f"Evaluate this emergency blood request:\n"
        f"- Patient Group Needed: {blood_group}\n"
        f"- Urgency Level: {urgency}\n"
        f"- Units: {units_required}\n"
        f"- Location: {hospital_name}, {city}\n"
        f"- Available Compatible Donors: {num_candidates}\n"
        f"Provide a concise, 2-sentence clinical coordination summary with triage recommendations."
    )

    ai_summary = ""
    engine_used = "qwen3 (ollama)"

    try:
        async with httpx.AsyncClient(timeout=3.5) as client:
            resp = await client.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.2, "num_predict": 100}
                }
            )
            if resp.status_code == 200:
                data = resp.json()
                ai_summary = data.get("response", "").strip()
    except Exception as exc:
        logger.debug(f"Ollama Qwen3 offline or unreachable ({exc}); using heuristic triage.")
        engine_used = "heuristic-clinical-engine"

    if not ai_summary:
        if num_candidates == 0:
            ai_summary = f"No active compatible {blood_group} donors currently detected within the specified search radius. Expanded regional matching and blood bank requisition recommended."
        else:
            closest_dist = prioritized_candidates[0].get("distance_km")
            dist_str = f"within {closest_dist:.1f} km" if closest_dist is not None else "in the same municipality"
            ai_summary = f"Identified {num_candidates} compatible {blood_group} donors with nearest donor {dist_str}. Dispatched prioritized emergency alert notifications for {urgency.upper()} protocol."

    return {
        "engine": engine_used,
        "model": OLLAMA_MODEL if engine_used == "qwen3 (ollama)" else "bloodlife-smart-matcher-v1",
        "triage_summary": ai_summary,
        "matched_donor_count": num_candidates,
        "priority_recommendation": "immediate_dispatch" if urgency in ("critical", "high") else "standard_queue",
        "prioritized_donors": prioritized_candidates[:5]
    }
