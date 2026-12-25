"""Shared test helpers."""

from __future__ import annotations

from typing import Any

import httpx

DEFAULT_PASSWORD = "StrongPass123"
PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n"
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 32


async def register_user(
    client: httpx.AsyncClient,
    *,
    email: str = "citizen@example.com",
    password: str = DEFAULT_PASSWORD,
    full_name: str = "Test Citizen",
    phone: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "email": email,
        "password": password,
        "full_name": full_name,
    }
    if phone is not None:
        payload["phone"] = phone
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def register_and_headers(
    client: httpx.AsyncClient,
    *,
    email: str = "citizen@example.com",
    full_name: str = "Test Citizen",
) -> tuple[dict[str, Any], dict[str, str]]:
    data = await register_user(client, email=email, full_name=full_name)
    return data, auth_headers(data["access_token"])


async def upload_document(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    *,
    filename: str = "aadhaar.pdf",
    content: bytes = PDF_BYTES,
    content_type: str = "application/pdf",
    document_type: str = "aadhaar",
) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": (filename, content, content_type)},
        data={"document_type": document_type},
    )
    assert response.status_code == 201, response.text
    return response.json()


async def complete_profile(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    **overrides: Any,
) -> dict[str, Any]:
    profile: dict[str, Any] = {
        "date_of_birth": "1995-05-15",
        "gender": "female",
        "state": "Telangana",
        "district": "Hyderabad",
        "category": "obc",
        "annual_income": 150000,
        "occupation": "farmer",
        "is_student": False,
        "is_farmer": True,
        "disability_percentage": 0,
    }
    profile.update(overrides)
    response = await client.patch("/api/v1/users/me", headers=headers, json=profile)
    assert response.status_code == 200, response.text
    return response.json()
