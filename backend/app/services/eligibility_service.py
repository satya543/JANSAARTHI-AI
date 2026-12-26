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
        score = round((len(matched) / evaluated) * 100, 2) if evaluated > 0 else 0.0

        if unmet:
            status = EligibilityStatus.not_eligible
        elif missing:
            status = EligibilityStatus.needs_more_info
        else:
            status = EligibilityStatus.eligible

        return {
            "status": status.value,
            "eligible": status == EligibilityStatus.eligible,
            "score": 100.0 if status == EligibilityStatus.eligible and evaluated == 0 else score,
            "matched_criteria": matched,
            "unmet_criteria": unmet,
            "missing_information": missing,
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
        else:
            schemes, _ = await self.schemes.list(
                state=profile.get("state"),
                active_only=True,
                skip=0,
                limit=100,
            )
            if not schemes:
                schemes, _ = await self.schemes.list(active_only=True, skip=0, limit=100)

        now = utcnow()
        evaluated_items: list[dict[str, Any]] = []
        for scheme in schemes:
            evaluation = self._evaluate(scheme, profile)
            ELIGIBILITY_ASSESSMENTS.labels(status=evaluation["status"]).inc()
            evaluated_items.append(
                {
                    "user_id": str(user["id"]),
                    "scheme_id": str(scheme["id"]),
                    "scheme_slug": scheme.get("slug"),
                    "scheme_name": scheme.get("name", ""),
                    "status": evaluation["status"],
                    "eligible": evaluation["eligible"],
                    "score": evaluation["score"],
                    "matched_criteria": evaluation["matched_criteria"],
                    "unmet_criteria": evaluation["unmet_criteria"],
                    "missing_information": evaluation["missing_information"],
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
