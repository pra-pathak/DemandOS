"""Read-only question templates. Only explicit topics return claims."""


def answer(obj, uid, key, topic):
    for line, series in zip(obj["plan"]["lines"], obj["run"]["series"]):
        if line["id"] != key or series["id"] != key:
            continue
        evidence = {
            "forecast": {
                "model": series["model"],
                "target": obj["run"]["target"],
                "origin": obj["run"]["origin"],
                "observations": series["health"]["valid"],
                "censored": series["health"]["censored"],
            },
            "order": {
                k: line.get(k)
                for k in [
                    "free",
                    "inbound",
                    "ip",
                    "target",
                    "raw",
                    "rounded",
                    "qty",
                    "reason",
                ]
            },
            "limits": {
                k: line.get(k)
                for k in ["pack", "moq", "lead", "cap", "maxUnits", "blocked"]
            },
        }
        if topic in evidence:
            return {
                "status": "answered",
                "claims": evidence[topic],
                "citation": {
                    "run": uid,
                    "key": key,
                    "source": obj["run"]["source"],
                    "topic": topic,
                },
            }
    return {"status": "abstain", "claims": {}}
