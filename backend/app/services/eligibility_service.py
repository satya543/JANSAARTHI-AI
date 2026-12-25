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
            "gender",
            "state",
            "category",
            "annual_income",
            "occupation",
            "is_student",
            "is_farmer",
            "disability_percentage",
        )
        profile = {key: user.get(key) for key in keys}
        for key, value in override.items():
            profile[key] = value
        return profile

    @staticmethod
    def _evaluate(
        scheme: dict[str, Any], profile: dict[str, Any]
    ) -> dict[str, Any]:
        criteria = scheme.get("eligibility_criteria") or {}
        matched: list[str] = []
        unmet: list[str] = []
        missing: list[str] = []

        def add_missing(field_name: str) -> None:
            if field_name not in missing:
                missing.append(field_name)

        dob = _parse_date_of_birth(profile.get("date_of_birth"))
        age = _calculate_age(dob) if dob else None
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
            schemes, _ = await self.schemes.list(active_only=True, skip=0, limit=500)

        now = utcnow()
        results: list[dict[str, Any]] = []
        for scheme in schemes:
            evaluation = self._evaluate(scheme, profile)
            assessment_doc = {
                "user_id": parse_uuid(user["id"], "user_id"),
                "scheme_id": parse_uuid(scheme["id"], "scheme_id"),
                "scheme_slug": scheme.get("slug"),
                "scheme_name": scheme.get("name", ""),
                "status": evaluation["status"],
                "eligible": evaluation["eligible"],
                "score": evaluation["score"],
                "matched_criteria": evaluation["matched_criteria"],
                "unmet_criteria": evaluation["unmet_criteria"],
                "missing_information": evaluation["missing_information"],
                "profile_snapshot": profile,
                "created_at": now,
            }
            created = await self.assessments.create(assessment_doc)
            ELIGIBILITY_ASSESSMENTS.labels(status=evaluation["status"]).inc()
            results.append(created)

        eligible_count = sum(1 for item in results if item.get("eligible"))
        return {
            "assessments": results,
            "total": len(results),
            "eligible_count": eligible_count,
        }

    async def get_assessment(self, user_id: str, assessment_id: str) -> dict[str, Any]:
        assessment = await self.assessments.find_by_id(assessment_id)
        if assessment is None or str(assessment.get("user_id")) != str(user_id):
            raise NotFoundError("Eligibility assessment not found", "assessment_not_found")
        return assessment

    async def history(
        self,
        user_id: str,
        *,
        scheme_id: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        skip = (page - 1) * page_size
        docs, total = await self.assessments.list_by_user(
            user_id, scheme_id=scheme_id, skip=skip, limit=page_size
        )
        return build_page(docs, total, page, page_size)
