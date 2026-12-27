"""Rule-based eligibility assessment service."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.core.exceptions import NotFoundError
from app.core.monitoring import ELIGIBILITY_ASSESSMENTS
from app.models.enums import EligibilityStatus
from app.repositories.eligibility import EligibilityRepository
from app.repositories.schemes import SchemeRepository
from app.schemas.eligibility import EligibilityAssessRequest
from app.utils.pagination import build_page
from app.utils.time import utcnow
from app.utils.validators import parse_uuid


def _parse_date_of_birth(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None
    return None


def _calculate_age(date_of_birth: date) -> int:
    today = date.today()
    return (
        today.year
        - date_of_birth.year
        - ((today.month, today.day) < (date_of_birth.month, date_of_birth.day))
    )


class EligibilityService:
    def __init__(self, db: Any) -> None:
        self.schemes = SchemeRepository(db)
        self.assessments = EligibilityRepository(db)

    @staticmethod
    def _build_profile(user: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
        keys = (
            "date_of_birth",
            "age",
            "gender",
            "state",
            "district",
            "category",
            "annual_income",
            "occupation",
            "is_student",
            "is_farmer",
            "disability_percentage",
            "disability_status",
            "beneficiary_categories",
        )
        profile = {key: user.get(key) for key in keys}
        for key, value in override.items():
            profile[key] = value
        if profile.get("annual_income") is None and override.get("annual_family_income") is not None:
            profile["annual_income"] = override.get("annual_family_income")
        if not profile.get("category") and override.get("social_category"):
            profile["category"] = override.get("social_category")
        beneficiaries = [str(b).lower() for b in (profile.get("beneficiary_categories") or [])]
        if "woman" in beneficiaries and not profile.get("gender"):
            profile["gender"] = "female"
        if "student" in beneficiaries and profile.get("is_student") is None:
            profile["is_student"] = True
        if "farmer" in beneficiaries and profile.get("is_farmer") is None:
            profile["is_farmer"] = True
        if "disability" in beneficiaries and profile.get("disability_percentage") is None:
            profile["disability_percentage"] = 40
        if profile.get("disability_status") is True and profile.get("disability_percentage") is None:
            profile["disability_percentage"] = 40
        return profile

    @staticmethod
    def _evaluate(
        scheme: dict[str, Any], profile: dict[str, Any]
    ) -> dict[str, Any]:
        raw_rules = scheme.get("eligibility_rules") or scheme.get("eligibility_criteria") or {}
        criteria = raw_rules if isinstance(raw_rules, dict) else {}
        matched: list[str] = []
        unmet: list[str] = []
        missing: list[str] = []

        def add_missing(field_name: str) -> None:
            if field_name not in missing:
                missing.append(field_name)

        dob = _parse_date_of_birth(profile.get("date_of_birth"))
        age = _calculate_age(dob) if dob else (int(profile["age"]) if profile.get("age") is not None else None)
        min_age = criteria.get("min_age")
        max_age = criteria.get("max_age")
        if min_age is not None or max_age is not None:
            if age is None:
                add_missing("date_of_birth")
            else:
                lower_ok = min_age is None or age >= min_age
                upper_ok = max_age is None or age <= max_age
                if lower_ok and upper_ok:
                    matched.append(f"Age {age} meets the required range")
                else:
                    bounds = f"{min_age if min_age is not None else 0}-{max_age if max_age is not None else 'any'}"
                    unmet.append(f"Age {age} is outside the required range ({bounds} years)")

        genders = criteria.get("genders")
        if genders:
            gender = profile.get("gender")
            if not gender:
                add_missing("gender")
            elif str(gender).lower() in {str(g).lower() for g in genders}:
                matched.append("Gender requirement met")
            else:
                unmet.append(f"Scheme is limited to: {', '.join(genders)}")

        categories = criteria.get("categories")
        if categories:
            category = profile.get("category")
            if not category:
                add_missing("category")
            elif str(category).lower() in {str(c).lower() for c in categories}:
                matched.append("Social category requirement met")
            else:
                unmet.append(f"Scheme is limited to categories: {', '.join(categories)}")

        max_income = criteria.get("max_annual_income")
        if max_income is not None:
            income = profile.get("annual_income")
            if income is None:
                add_missing("annual_income")
            elif float(income) <= float(max_income):
                matched.append("Annual income is within the limit")
            else:
                unmet.append(
                    f"Annual income exceeds the limit of Rs {int(float(max_income)):,}"
                )

        occupations = criteria.get("occupations")
        if occupations:
            occupation = profile.get("occupation")
            if not occupation:
                add_missing("occupation")
            elif str(occupation).lower() in {str(o).lower() for o in occupations}:
                matched.append("Occupation requirement met")
            else:
                unmet.append(f"Scheme is meant for: {', '.join(occupations)}")

        states = criteria.get("states")
        if states:
            allowed_states = {str(s).lower() for s in states}
            if "all" not in allowed_states and "central" not in allowed_states:
                state = profile.get("state")
                if not state:
                    add_missing("state")
                elif str(state).lower() in allowed_states:
                    matched.append("State requirement met")
                else:
                    unmet.append(f"Scheme is available in: {', '.join(states)}")

        if criteria.get("requires_student") is True:
            is_student = profile.get("is_student")
            if is_student is None:
                add_missing("is_student")
            elif is_student:
                matched.append("Student status requirement met")
            else:
                unmet.append("Applicant must be a student")

        if criteria.get("requires_farmer") is True:
            is_farmer = profile.get("is_farmer")
            if is_farmer is None:
                add_missing("is_farmer")
            elif is_farmer:
                matched.append("Farmer status requirement met")
            else:
                unmet.append("Applicant must be a farmer")

        min_disability = criteria.get("min_disability_percentage")
        if min_disability is not None:
            disability = profile.get("disability_percentage")
            if disability is None:
                add_missing("disability_percentage")
            elif float(disability) >= float(min_disability):
                matched.append("Disability percentage requirement met")
            else:
                unmet.append(
                    f"Disability percentage must be at least {min_disability}%"
                )

        evaluated = len(matched) + len(unmet)
        if not criteria:
            # Source record lacks structured eligibility_rules; never fabricate 100% eligibility.
            state_val = str(scheme.get("state") or "central").strip().lower()
            user_state = str(profile.get("state") or "").strip().lower()
            text_blob = " ".join(
                str(scheme.get(k) or "")
                for k in ("name", "description", "benefit_summary", "category", "ministry")
            ).lower()

            relevance_hits: list[str] = []
            if state_val in {"central", "all"}:
                relevance_hits.append("Applicable at Central / All-India level")
            elif user_state and state_val == user_state:
                relevance_hits.append(f"State matches {profile.get('state')}")
            elif user_state and state_val and state_val not in {"central", "all"}:
                unmet.append(f"Scheme is restricted to {scheme.get('state')}")

            beneficiaries = [str(b).lower() for b in (profile.get("beneficiary_categories") or [])]
            kw_map = {
                "farmer": ("farmer", "kisan", "agri", "krishi", "crop", "rythu"),
                "student": ("student", "scholarship", "matric", "fellowship", "education", "tuition"),
                "woman": ("woman", "women", "mahila", "girl", "maternity", "widow"),
                "senior_citizen": ("senior", "elderly", "old age", "pension", "vridha"),
            }
            for b in beneficiaries:
                for kw in kw_map.get(b, ()):
                    if kw in text_blob:
                        relevance_hits.append(f"Matches {b.replace('_', ' ')} profile keyword ('{kw}')")
                        break

            if unmet:
                return {
                    "status": EligibilityStatus.not_eligible.value,
                    "detail_status": "LIKELY_NOT_ELIGIBLE",
                    "eligible": False,
                    "score": 0.0,
                    "matched_criteria": relevance_hits,
                    "unmet_criteria": unmet,
                    "missing_information": ["Structured eligibility rules not provided in source record"],
                    "explanation": f"Scheme is restricted to {scheme.get('state')}, which does not match your state.",
                    "evidence_completeness": "incomplete_source_rules",
                }

            rel_score = min(85.0, 40.0 + len(relevance_hits) * 20.0) if relevance_hits else 25.0
            return {
                "status": EligibilityStatus.needs_more_info.value,
                "detail_status": "SOURCE_DATA_INCOMPLETE",
                "eligible": False,
                "score": rel_score,
                "matched_criteria": relevance_hits,
                "unmet_criteria": [],
                "missing_information": ["Structured eligibility rules not available in database source"],
                "explanation": (
                    "This scheme matches your state/profile context, but the database source lacks "
                    "machine-readable eligibility rules. Verify final eligibility on the official portal."
                ),
                "evidence_completeness": "incomplete_source_rules",
            }

        score = round((len(matched) / evaluated) * 100, 2) if evaluated > 0 else 0.0
        if unmet:
            status = EligibilityStatus.not_eligible
            detail_status = "LIKELY_NOT_ELIGIBLE"
            explanation = "One or more structured eligibility conditions were not satisfied."
        elif missing:
            status = EligibilityStatus.needs_more_info
            detail_status = "MORE_INFORMATION_REQUIRED"
            explanation = "Additional profile fields are needed to complete rule evaluation."
        else:
            status = EligibilityStatus.eligible
            detail_status = "LIKELY_ELIGIBLE"
            explanation = "All available structured eligibility conditions are satisfied."

        return {
            "status": status.value,
            "detail_status": detail_status,
            "eligible": status == EligibilityStatus.eligible,
            "score": score,
            "matched_criteria": matched,
            "unmet_criteria": unmet,
            "missing_information": missing,
            "explanation": explanation,
            "evidence_completeness": "structured_rules_evaluated",
        }

    async def assess(
        self, user: dict[str, Any], payload: EligibilityAssessRequest
    ) -> dict[str, Any]:
        override: dict[str, Any] = {}
        if payload.profile_override is not None:
            override = payload.profile_override.model_dump(exclude_unset=True, mode="json")
        profile = self._build_profile(user, override)

        if payload.scheme_id:
            scheme = await self.schemes.find_by_identifier(payload.scheme_id)
            if scheme is None:
                raise NotFoundError("Scheme not found", "scheme_not_found")
            schemes = [scheme]
            total_db = 1
        else:
            beneficiaries = [str(b).lower() for b in (profile.get("beneficiary_categories") or [])]
            search_terms: list[str] = []
            if "farmer" in beneficiaries or profile.get("is_farmer"):
                search_terms.extend(["farmer", "kisan", "agriculture"])
            elif "student" in beneficiaries or profile.get("is_student"):
                search_terms.extend(["scholarship", "student", "fellowship"])
            elif "woman" in beneficiaries or str(profile.get("gender") or "").lower() == "female":
                search_terms.extend(["women", "woman", "mahila"])
            elif "senior_citizen" in beneficiaries or (profile.get("age") is not None and int(profile["age"]) >= 60):
                search_terms.extend(["senior", "pension", "elderly"])
            elif profile.get("disability_status") or (profile.get("disability_percentage") or 0) > 0:
                search_terms.extend(["disability", "divyang"])

            seen_ids: set[str] = set()
            schemes = []
            total_db = 0
            for term in search_terms[:3]:
                batch, total_db = await self.schemes.list(
                    search=term,
                    state=profile.get("state"),
                    active_only=True,
                    skip=0,
                    limit=25,
                )
                for s in batch:
                    if s["id"] not in seen_ids:
                        seen_ids.add(s["id"])
                        schemes.append(s)

            if len(schemes) < 15:
                general_batch, total_general = await self.schemes.list(
                    state=profile.get("state"),
                    active_only=True,
                    skip=0,
                    limit=30,
                )
                total_db = max(total_db, total_general)
                for s in general_batch:
                    if s["id"] not in seen_ids:
                        seen_ids.add(s["id"])
                        schemes.append(s)

            if not schemes:
                schemes, total_db = await self.schemes.list(active_only=True, skip=0, limit=30)

        now = utcnow()
        evaluated_items: list[dict[str, Any]] = []
        with_rules = 0
        incomplete_rules = 0
        for scheme in schemes:
            evaluation = self._evaluate(scheme, profile)
            if evaluation.get("evidence_completeness") == "structured_rules_evaluated":
                with_rules += 1
            else:
                incomplete_rules += 1
            ELIGIBILITY_ASSESSMENTS.labels(status=evaluation["status"]).inc()
            evaluated_items.append(
                {
                    "user_id": str(user["id"]),
                    "scheme_id": str(scheme["id"]),
                    "scheme_slug": scheme.get("slug"),
                    "scheme_name": scheme.get("name", ""),
                    "status": evaluation["status"],
                    "detail_status": evaluation["detail_status"],
                    "eligible": evaluation["eligible"],
                    "score": evaluation["score"],
                    "matched_criteria": evaluation["matched_criteria"],
                    "unmet_criteria": evaluation["unmet_criteria"],
                    "missing_information": evaluation["missing_information"],
                    "explanation": evaluation.get("explanation"),
                    "source_reference": scheme.get("source_url") or scheme.get("official_url"),
                    "evidence_completeness": evaluation.get("evidence_completeness"),
                    "scheme_category": scheme.get("category"),
                    "scheme_ministry": scheme.get("ministry"),
                    "scheme_state": scheme.get("state"),
                    "official_url": scheme.get("official_url") or scheme.get("application_url"),
                    "created_at": now.isoformat(),
                }
            )

        evaluated_items.sort(
            key=lambda item: (bool(item.get("eligible")), float(item.get("score") or 0.0)),
            reverse=True,
        )
        top_items = evaluated_items if payload.scheme_id else evaluated_items[:30]

        created_row = await self.assessments.create(
            {
                "user_id": parse_uuid(user["id"], "user_id"),
                "input_profile": profile,
                "matched_schemes": top_items,
                "created_at": now,
            }
        )
        row_id = str(created_row["id"])
        results = [
            {
                **item,
                "id": f"{row_id}--{item['scheme_id']}" if len(top_items) > 1 else row_id,
            }
            for item in top_items
        ]

        eligible_count = sum(1 for item in results if item.get("eligible"))
        return {
            "assessments": results,
            "total": len(results),
            "eligible_count": eligible_count,
            "data_completeness": {
                "total_database_schemes": total_db,
                "evaluated_candidates": len(schemes),
                "with_structured_rules": with_rules,
                "incomplete_source_records": incomplete_rules,
                "disclaimer": (
                    "Schemes marked SOURCE_DATA_INCOMPLETE lack structured rules in the source dataset "
                    "and are never presented as guaranteed eligible."
                ),
            },
        }

    @staticmethod
    def _unpack_rows(rows: list[dict[str, Any]], *, scheme_id: str | None = None) -> list[dict[str, Any]]:
        unpacked: list[dict[str, Any]] = []
        for row in rows:
            if "scheme_id" in row and "scheme_name" in row:
                if scheme_id and str(row.get("scheme_id")) != str(scheme_id):
                    continue
                unpacked.append(row)
                continue
            row_id = str(row.get("id", ""))
            created_at = row.get("created_at") or utcnow()
            user_id = str(row.get("user_id", ""))
            matched_list = row.get("matched_schemes") or []
            for item in matched_list:
                if not isinstance(item, dict):
                    continue
                if scheme_id and str(item.get("scheme_id")) != str(scheme_id):
                    continue
                default_id = row_id if len(matched_list) == 1 else f"{row_id}--{item.get('scheme_id', '')}"
                unpacked.append(
                    {
                        "id": item.get("id") or default_id,
                        "user_id": item.get("user_id") or user_id,
                        "scheme_id": str(item.get("scheme_id", "")),
                        "scheme_slug": item.get("scheme_slug"),
                        "scheme_name": item.get("scheme_name", ""),
                        "status": item.get("status", EligibilityStatus.needs_more_info.value),
                        "eligible": bool(item.get("eligible", False)),
                        "score": float(item.get("score") or 0.0),
                        "matched_criteria": item.get("matched_criteria") or [],
                        "unmet_criteria": item.get("unmet_criteria") or [],
                        "missing_information": item.get("missing_information") or [],
                        "created_at": item.get("created_at") or created_at,
                    }
                )
        return unpacked

    async def get_assessment(self, user_id: str, assessment_id: str) -> dict[str, Any]:
        base_id, _, target_scheme = assessment_id.partition("--")
        assessment = await self.assessments.find_by_id(base_id)
        if assessment is None or str(assessment.get("user_id")) != str(user_id):
            raise NotFoundError("Eligibility assessment not found", "assessment_not_found")
        items = self._unpack_rows([assessment], scheme_id=target_scheme or None)
        if not items:
            raise NotFoundError("Eligibility assessment not found", "assessment_not_found")
        return items[0]

    async def history(
        self,
        user_id: str,
        *,
        scheme_id: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        if scheme_id:
            parse_uuid(scheme_id, "scheme_id")
        skip = (page - 1) * page_size
        docs, _ = await self.assessments.list_by_user(
            user_id, scheme_id=None, skip=0, limit=50
        )
        unpacked = self._unpack_rows(docs, scheme_id=scheme_id)
        paged = unpacked[skip : skip + page_size]
        return build_page(paged, len(unpacked), page, page_size)
