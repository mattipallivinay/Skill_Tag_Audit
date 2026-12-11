"""Reproduce the per-JD audit from the two original CSVs (Python 3.10+)."""

import argparse
from collections import Counter
import csv
import json
import re


ALIASES = {
    "excel": "Microsoft Excel",
    "financial modeling": "Financial Modelling",
    "js": "JavaScript",
    "ml": "Machine Learning",
    "node": "Node.js",
    "postgres": "PostgreSQL",
}
REQUIREMENT = re.compile(
    r"(?:^|\. )(?:Required: |We need someone who knows |"
    r"You must be comfortable with |You will use )([^.!?]+(?:\.js[^.!?]*)*)"
    r"(?=\. |\.$|$)"
)
OPTIONAL = re.compile(
    r"(?:^|\. )(?:(?:Nice to have: |Bonus if you have used )"
    r"([^.!?]+(?:\.js[^.!?]*)*)|([^.!?]+) is a plus, not a must)\."
)
FIELDS = [
    "jd_id", "title", "model_tags", "required_clause", "optional_clause",
    "required_skills", "optional_skills", "right_tags", "wrong_tags", "missing_skills",
    "wrong_optional_tags", "wrong_unsupported_tags", "wrong_outside_taxonomy_tags",
    "alias_mappings", "right_count", "wrong_count", "missing_count",
]


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def listed_skills(text, taxonomy):
    tokens = re.split(r",\s*(?:and\s+)?|\s+and\s+", text)
    return [taxonomy[token.strip().casefold()] for token in tokens]


def audit_job(job, taxonomy):
    description = job["description"]
    required_match, = REQUIREMENT.finditer(description)
    optional_match, = OPTIONAL.finditer(description)
    required = listed_skills(required_match[1].removesuffix(" every day"), taxonomy)
    optional = listed_skills(optional_match[1] or optional_match[2], taxonomy)
    assert len(set(required)) == len(required) and not set(required) & set(optional)

    tags = [tag.strip() for tag in job["model_tags"].split(";") if tag.strip()]
    right, wrong, matched, mappings = [], [], set(), []
    reasons = {"optional": [], "unsupported": [], "outside_taxonomy": []}
    for tag in tags:
        key = tag.casefold()
        canonical = ALIASES.get(key, taxonomy.get(key))
        if key in ALIASES:
            mappings.append(f"{tag} -> {canonical}")
        if canonical in required:
            # The supplied dataset has no duplicate canonical required predictions.
            if canonical in matched:
                raise ValueError(f"{job['jd_id']} repeats the required skill {canonical}")
            right.append(tag)
            matched.add(canonical)
        else:
            wrong.append(tag)
            if canonical is None:
                reasons["outside_taxonomy"].append(tag)
            elif canonical in optional:
                reasons["optional"].append(tag)
            else:
                reasons["unsupported"].append(tag)

    missing = [skill for skill in required if skill not in matched]
    join = "; ".join
    return {
        "jd_id": job["jd_id"],
        "title": job["title"],
        "model_tags": job["model_tags"],
        "required_clause": required_match[0].removeprefix(". "),
        "optional_clause": optional_match[0].removeprefix(". "),
        "required_skills": join(required),
        "optional_skills": join(optional),
        "right_tags": join(right),
        "wrong_tags": join(wrong),
        "missing_skills": join(missing),
        "wrong_optional_tags": join(reasons["optional"]),
        "wrong_unsupported_tags": join(reasons["unsupported"]),
        "wrong_outside_taxonomy_tags": join(reasons["outside_taxonomy"]),
        "alias_mappings": join(mappings),
        "right_count": len(right),
        "wrong_count": len(wrong),
        "missing_count": len(missing),
    }


def tag_list(cell):
    return cell.split("; ") if cell else []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs")
    parser.add_argument("skills")
    parser.add_argument("output_csv")
    args = parser.parse_args()

    skills = [row["skill"].strip() for row in read_csv(args.skills)]
    taxonomy = {skill.casefold(): skill for skill in skills}
    assert len(taxonomy) == len(skills) and set(ALIASES.values()) <= set(skills)

    jobs = read_csv(args.jobs)
    assert len(jobs) == len({job["jd_id"] for job in jobs}) == 50
    labels = [audit_job(job, taxonomy) for job in jobs]
    with open(args.output_csv, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(labels)

    totals = Counter()
    for row in labels:
        for key in ("right_count", "wrong_count", "missing_count"):
            totals[key] += row[key]
        for key in ("wrong_optional_tags", "wrong_unsupported_tags",
                    "wrong_outside_taxonomy_tags", "alias_mappings"):
            totals[key] += len(tag_list(row[key]))
        totals["jobs_with_missing"] += bool(row["missing_count"])
        totals["jobs_with_wrong"] += bool(row["wrong_count"])
        totals["required_count"] += len(tag_list(row["required_skills"]))
        totals["predicted_count"] += len(tag_list(row["model_tags"]))

    assert totals["predicted_count"] == totals["right_count"] + totals["wrong_count"]
    assert totals["required_count"] == totals["right_count"] + totals["missing_count"]
    assert totals["wrong_count"] == sum(totals[key] for key in (
        "wrong_optional_tags", "wrong_unsupported_tags", "wrong_outside_taxonomy_tags"
    ))
    print(json.dumps(dict(totals), indent=2))


if __name__ == "__main__":
    main()
