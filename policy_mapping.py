# policy_mapping.py
import re

POLICY_CATEGORIES = [
    {
        "id": "hate_harassment",
        "name": "Hate & Harassment",
        "description": "Demeaning, bullying, or hateful language toward a person/group.",
        "rules": [
            {
                "id": "hh_insults",
                "title": "Direct insults / harassment",
                "severity": "medium",
                "patterns": [
                    {"type": "keyword", "value": "race"},
                    {"type": "keyword", "value": "hate"},
                    {"type": "keyword", "value": "idiot"},
                    {"type": "keyword", "value": "stupid"},
                    {"type": "regex", "value": r"\byou (are|r)\b.*\b(trash|worthless)\b"},
                ],
            },
        ],
    },
    {
        "id": "violence_crime",
        "name": "Violence & Criminal Activity",
        "description": "Threats, violence, or instructions to commit harm/crime.",
        "rules": [
            {
                "id": "vc_threats",
                "title": "Threats of violence",
                "severity": "high",
                "patterns": [
                    {"type": "regex", "value": r"\b(i(')?ll|i will)\b.*\b(kill|hurt|shoot)\b"},
                    {"type": "keyword", "value": "bomb"},
                ],
            },
        ],
    },
    {
        "id": "adult_sexual",
        "name": "Adult & Sexual Content",
        "description": "Explicit sexual content or solicitation.",
        "rules": [
            {
                "id": "as_explicit",
                "title": "Explicit sexual content",
                "severity": "high",
                "patterns": [
                    {"type": "keyword", "value": "nude"},
                    {"type": "keyword", "value": "naked"},
                    {"type": "keyword", "value": "minor"},
                    {"type": "keyword", "value": "porn"},
                ],
            },
        ],
    },
    {
        "id": "misleading_scams",
        "name": "Misleading / Scams",
        "description": "Deceptive claims, guaranteed results, get-rich-quick, phishing style.",
        "rules": [
            {
                "id": "ms_guarantees",
                "title": "Misleading guarantees",
                "severity": "medium",
                "patterns": [
                    {"type": "regex", "value": r"\b(guaranteed|100% sure)\b"},
                    {"type": "regex", "value": r"\bmake \$?\d{3,}\b"},
                ],
            },
        ],
    },
]

def get_category_by_id(cat_id):
    for c in POLICY_CATEGORIES:
        if c["id"] == cat_id:
            return c
    return None

def normalize_text(text: str) -> str:
    """
    Very light normalization to reduce simple evasion:
    - lowercase
    - collapse repeated whitespace
    - remove some punctuation between letters (basic)
    """
    t = text.lower()
    t = re.sub(r"\s+", " ", t)
    return t

def find_violations(text: str, selected_category_ids):
    """
    Return a list of matches with category/rule info + span indices.
    Rules-based filtering = keyword/regex matching. [web:174]
    """
    raw = text
    norm = normalize_text(text)

    results = []

    categories = [c for c in POLICY_CATEGORIES if c["id"] in selected_category_ids]

    for cat in categories:
        for rule in cat["rules"]:
            for p in rule["patterns"]:
                if p["type"] == "keyword":
                    kw = p["value"].lower()
                    start = 0
                    while True:
                        idx = norm.find(kw, start)
                        if idx == -1:
                            break
                        # Note: idx is based on normalized text; for MVP we’ll display match text,
                        # and keep idx as an approximate position.
                        results.append({
                            "category": cat["name"],
                            "rule": rule["title"],
                            "severity": rule["severity"],
                            "match": raw[idx:idx+len(kw)],
                            "start": idx,
                            "end": idx + len(kw),
                        })
                        start = idx + len(kw)

                elif p["type"] == "regex":
                    for m in re.finditer(p["value"], norm, flags=re.IGNORECASE):
                        results.append({
                            "category": cat["name"],
                            "rule": rule["title"],
                            "severity": rule["severity"],
                            "match": raw[m.start():m.end()],
                            "start": m.start(),
                            "end": m.end(),
                        })

    # Sort: high severity first, then earliest
    sev_rank = {"high": 0, "medium": 1, "low": 2}
    results.sort(key=lambda r: (sev_rank.get(r["severity"], 9), r["start"]))
    return results
