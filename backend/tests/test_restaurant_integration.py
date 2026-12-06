import io
import pytest
from PIL import Image

from unittest.mock import patch
from app.core.config import settings

from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.services.storage_service import UploadedImage


def png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), color=(20, 120, 200)).save(buffer, format="PNG")
    return buffer.getvalue()

def auth_headers(client: TestClient) -> dict[str, str]:
    response = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_get_restaurant_requires_authentication():
    with TestClient(app) as client:
        response = client.get("/api/v1/settings/restaurant-profile")

        assert response.status_code == 401


def test_get_restaurant_returns_settings_and_service_types():
    with TestClient(app) as client:
        headers = auth_headers(client)
        response = client.get("/api/v1/settings/restaurant-profile", headers=headers)

        assert response.status_code == 200
        body = response.json()
        assert body["restaurant"]["name"]
        assert isinstance(body["service_types"], list)


def test_update_restaurant_partial_form_preserves_existing_settings():
    with TestClient(app) as client:
        headers = auth_headers(client)
        before = client.get("/api/v1/settings/restaurant-profile", headers=headers)
        assert before.status_code == 200

        response = client.patch(
            "/api/v1/settings/restaurant-profile",
            headers=headers,
            data={"name": "Integration Test Restaurant"},
        )

        assert response.status_code == 200
        updated = response.json()["restaurant"]
        original = before.json()["restaurant"]
        assert updated["name"] == "Integration Test Restaurant"
        assert updated["phone_number"] == original["phone_number"]
        assert updated["address"] == original["address"]


@pytest.mark.parametrize("phone_number", ["02 555 0123", "(02) 555-0123", "+66 2 555 0123"])
def test_update_restaurant_accepts_formatted_phone_number(phone_number: str):
    with TestClient(app) as client:
        response = client.patch(
            "/api/v1/settings/restaurant-profile",
            headers=auth_headers(client),
            data={"phone_number": phone_number},
        )
        assert response.status_code == 200
        assert response.json()["restaurant"]["phone_number"] == phone_number


@pytest.mark.parametrize("phone_number", ["call us", "123456", "1234567890123456", "(02 555-0123"])
def test_update_restaurant_rejects_invalid_phone_number(phone_number: str):
    profile_url = "/api/v1/settings/restaurant-profile"
    with TestClient(app) as client:
        headers = auth_headers(client)
        before = client.get(profile_url, headers=headers)
        assert before.status_code == 200

        response = client.patch(
            profile_url,
            headers=headers,
            data={"phone_number": phone_number},
        )
        assert response.status_code == 422
        assert response.json()["error"] == "Enter a phone number with 7 to 15 digits"

        after = client.get(profile_url, headers=headers)
        assert after.status_code == 200
        assert after.json()["restaurant"] == before.json()["restaurant"]


def test_restaurant_profile_survives_backend_restart():
    profile_url = "/api/v1/settings/restaurant-profile"
    profile = {
        "name": "Restart Test Restaurant",
        "phone_number": "02 555 0123",
        "address": "Bangkok, Thailand",
    }
    logo = UploadedImage(
        filename="uploads/restaurants/restart-test.webp",
        image_url="http://localhost:8333/pos-dev-media/uploads/restaurants/restart-test.webp",
    )
    startup_session = sessionmaker(
        bind=app.state.test_db_connection,
        join_transaction_mode="create_savepoint",
    )

    with patch("app.db.init_db.Session", new=lambda _engine: startup_session()):
        with TestClient(app) as client:
            headers = auth_headers(client)
            with (
                patch("app.api.v1.settings_restaurant.StorageService.upload_image", return_value=logo),
                patch("app.api.v1.settings_restaurant.StorageService.delete_file"),
            ):
                response = client.patch(
                    profile_url,
                    headers=headers,
                    data=profile,
                    files={"image": ("logo.png", png_bytes(), "image/png")},
                )
            assert response.status_code == 200
            updated = response.json()
            assert updated["restaurant"] == {**profile, "image_url": logo.image_url}

            service_type = updated["service_types"][0]
            response = client.patch(
                f"/api/v1/settings/service_type/{service_type['id']}",
                headers=headers,
                json={"active": not service_type["active"]},
            )
            assert response.status_code == 200
            updated_service_type = response.json()

        with TestClient(app) as client:
            response = client.get(profile_url, headers=headers)
            assert response.status_code == 200
            persisted = response.json()
            assert persisted["restaurant"] == updated["restaurant"]
            assert updated_service_type in persisted["service_types"]


def test_update_restaurant_with_logo_stores_logo_url():
    with TestClient(app) as client:
        headers = auth_headers(client)
        response = client.patch(
            "/api/v1/settings/restaurant-profile",
            headers=headers,
            data={"name": "Restaurant With Logo"},
            files={"image": ("restaurant-logo.png", png_bytes(), "image/png")},
        )

        assert response.status_code == 200
        image_url = response.json()["restaurant"]["image_url"]
        assert image_url is not None
        assert "/restaurants/" in image_url
        assert image_url.endswith(".webp")
        
def test_oversized_restaurant_logo_preserves_existing_logo():
    profile_url = "/api/v1/settings/restaurant-profile"
    with TestClient(app) as client:
        headers = auth_headers(client)
        first_response = client.patch(
            profile_url,
            headers=headers,
            files={"image": ("existing-logo.png", png_bytes(), "image/png")},
        )
        assert first_response.status_code == 200
        original_profile = first_response.json()["restaurant"]
        assert original_profile["image_url"]

        with (
            patch("app.api.v1.settings_restaurant.StorageService.upload_image") as upload,
            patch("app.api.v1.settings_restaurant.StorageService.delete_file") as delete,
        ):
            response = client.patch(
                profile_url,
                headers=headers,
                files={"image": ("oversized.png", bytes(5 * 1024 * 1024 + 1), "image/png")},
            )
        assert response.status_code == 413
        assert response.json()["error"] == "Logo must be 5 MB or smaller"
        upload.assert_not_called()
        delete.assert_not_called()

        persisted = client.get(profile_url, headers=headers)
        assert persisted.status_code == 200
        assert persisted.json()["restaurant"] == original_profile


def test_update_restaurant_with_new_logo_deletes_old_logo():
    with TestClient(app) as client:
        headers = auth_headers(client)

        first_response = client.patch(
            "/api/v1/settings/restaurant-profile",
            headers=headers,
            files={"image": ("old-logo.png", png_bytes(), "image/png")},
        )
        assert first_response.status_code == 200

        old_image_url = first_response.json()["restaurant"]["image_url"]
        old_filename = old_image_url.rsplit(
            f"/{settings.OBJECT_STORAGE_BUCKET}/", 1
        )[-1]

        with patch(
            "app.api.v1.settings_restaurant.StorageService.delete_file"
        ) as delete_file_mock:
            second_response = client.patch(
                "/api/v1/settings/restaurant-profile",
                headers=headers,
                files={"image": ("new-logo.png", png_bytes(), "image/png")},
            )

        assert second_response.status_code == 200
        new_image_url = second_response.json()["restaurant"]["image_url"]

        assert new_image_url != old_image_url
        delete_file_mock.assert_called_once_with(old_filename)


@pytest.mark.parametrize("active", [True, False])
def test_update_service_type_partial_active_value(active: bool):
    with TestClient(app) as client:
        headers = auth_headers(client)
        restaurant = client.get("/api/v1/settings/restaurant-profile", headers=headers)
        assert restaurant.status_code == 200
        service_type = restaurant.json()["service_types"][0]

        response = client.patch(
            f"/api/v1/settings/service_type/{service_type['id']}",
            headers=headers,
            json={
                "active": active,
            },
        )

        assert response.status_code == 200
        assert response.json()["active"] is active

