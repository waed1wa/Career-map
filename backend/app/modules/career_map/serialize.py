"""Карта в JSON для клиента. Один формат для демо-карты и для карты из очереди."""

from app.modules.career_map.domain import CareerMap


def map_to_dict(career_map: CareerMap, profession_title: str = "") -> dict[str, object]:
    return {
        "profession_id": career_map.profession_id,
        "profession_title": profession_title,
        "steps_left": career_map.steps_left,
        "steps": [
            {
                "order": s.order,
                "skill": s.skill.value,
                "title": s.title,
                "status": s.status.value,
                "why": s.why,
                "explanation": s.explanation,
                "materials": [{"title": m.title, "url": m.url, "kind": m.kind.value} for m in s.materials],
            }
            for s in career_map.steps
        ],
    }
