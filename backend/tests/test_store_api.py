from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
import app as store_app


class StoreApiTests(unittest.TestCase):
    def setUp(self):
        self.storage = tempfile.TemporaryDirectory()
        self.database_patch = patch.object(
            store_app, "DATABASE", Path(self.storage.name) / "store.sqlite3"
        )
        self.database_patch.start()
        self.password_patch = patch.object(
            store_app, "ADMIN_PASSWORD", "test-store-password"
        )
        self.password_patch.start()
        store_app.app.config.update(TESTING=True)
        self.client = store_app.app.test_client()
        self.client.environ_base["HTTP_ORIGIN"] = "http://localhost"
        self.csrf_token = ""

    def tearDown(self):
        self.password_patch.stop()
        self.database_patch.stop()
        self.storage.cleanup()

    def sign_in(self):
        response = self.client.post(
            "/api/admin/login", json={"password": "test-store-password"}
        )
        if response.status_code == 200:
            self.csrf_token = response.get_json()["csrfToken"]
        return response

    def admin_headers(self):
        return {"X-CSRF-Token": self.csrf_token}

    def product(self, **overrides):
        return {
            "kind": "product",
            "title": "Organic mehndi cone trio",
            "description": "A little henna, mixed with love.",
            "priceInr": 350,
            "originalPriceInr": 450,
            "imageUrl": "/assets/images/ms-botique-mehndi.svg",
            "category": "Mehndi & clips",
            "isPublished": True,
            "isFeatured": True,
            "sortOrder": 0,
            **overrides,
        }

    def test_public_catalog_and_store_assets_are_available(self):
        catalog = self.client.get("/api/ms-botique/items")
        self.assertEqual(catalog.status_code, 200)
        items = catalog.get_json()["items"]
        self.assertEqual(sum(item["kind"] == "product" for item in items), 5)
        self.assertEqual(sum(item["kind"] == "post" for item in items), 3)
        self.assertTrue(all(item["isSample"] for item in items))
        for asset_path in (
            "/assets/images/ms-botique-logo.jpg",
            "/assets/images/ms-botique-mehndi.svg",
            "/assets/images/ms-botique-bangles.svg",
            "/assets/images/ms-botique-plants.svg",
        ):
            response = self.client.get(asset_path)
            self.assertEqual(response.status_code, 200, asset_path)
            response.close()

    def test_admin_can_create_update_unpublish_and_delete_products(self):
        self.assertEqual(
            self.client.get("/api/admin/ms-botique/items").status_code, 401
        )
        self.assertEqual(self.sign_in().status_code, 200)

        created = self.client.post(
            "/api/admin/ms-botique/items",
            json=self.product(),
            headers=self.admin_headers(),
        )
        self.assertEqual(created.status_code, 201)
        item = created.get_json()["item"]
        self.assertEqual(item["priceInr"], 350)
        self.assertFalse(item["isSample"])
        self.assertIn(
            item["id"],
            {
                entry["id"]
                for entry in self.client.get("/api/ms-botique/items").get_json()["items"]
            },
        )

        updated = self.client.put(
            f"/api/admin/ms-botique/items/{item['id']}",
            json=self.product(priceInr=375, isPublished=False),
            headers=self.admin_headers(),
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["item"]["priceInr"], 375)
        self.assertFalse(updated.get_json()["item"]["isPublished"])
        self.assertNotIn(
            item["id"],
            {
                entry["id"]
                for entry in self.client.get("/api/ms-botique/items").get_json()["items"]
            },
        )

        deleted = self.client.delete(
            f"/api/admin/ms-botique/items/{item['id']}",
            headers=self.admin_headers(),
        )
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(
            self.client.delete(
                f"/api/admin/ms-botique/items/{item['id']}",
                headers=self.admin_headers(),
            ).status_code,
            404,
        )

    def test_admin_can_update_homepage_and_optional_contact_settings(self):
        public_settings = self.client.get("/api/ms-botique/items").get_json()["settings"]
        self.assertEqual(public_settings["heroTitle"], "Small things.")
        self.assertEqual(public_settings["heroAccent"], "Big feel-good energy.")
        self.assertEqual(public_settings["contactPhone"], "")
        self.assertEqual(
            self.client.get("/api/admin/ms-botique/settings").status_code, 401
        )
        self.assertEqual(self.sign_in().status_code, 200)

        settings = {
            "heroTitle": "Little joys.",
            "heroAccent": "Made just for you.",
            "heroDescription": "Mehndi, bangles, clips, and plants.",
            "contactPhone": "+91 98765 43210",
            "contactWhatsApp": "+91 98765 43210",
            "contactEmail": "hello@example.com",
            "contactLocation": "Bengaluru",
        }
        updated = self.client.put(
            "/api/admin/ms-botique/settings",
            json=settings,
            headers={
                **self.admin_headers(),
                "Origin": "https://localhost",
                "X-Forwarded-Proto": "https",
            },
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["settings"], settings)
        self.assertEqual(
            self.client.get("/api/ms-botique/items").get_json()["settings"], settings
        )

        invalid = dict(settings, contactEmail="not-an-email")
        response = self.client.put(
            "/api/admin/ms-botique/settings",
            json=invalid,
            headers=self.admin_headers(),
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            self.client.get("/api/ms-botique/items").get_json()["settings"], settings
        )

    def test_admin_can_create_a_post_and_remove_every_item(self):
        self.assertEqual(self.sign_in().status_code, 200)
        post = {
            "kind": "post",
            "title": "Mehndi moments",
            "description": "A little update from the studio.",
            "imageUrl": "/assets/images/ms-botique-mehndi.svg",
            "category": "Mehndi & clips",
            "isPublished": True,
            "isFeatured": False,
            "sortOrder": 9,
        }
        created = self.client.post(
            "/api/admin/ms-botique/items",
            json=post,
            headers=self.admin_headers(),
        )
        self.assertEqual(created.status_code, 201)
        self.assertIsNone(created.get_json()["item"]["priceInr"])

        items = self.client.get("/api/admin/ms-botique/items").get_json()["items"]
        for item in items:
            self.assertEqual(
                self.client.delete(
                    f"/api/admin/ms-botique/items/{item['id']}",
                    headers=self.admin_headers(),
                ).status_code,
                200,
            )
        self.assertEqual(
            self.client.get("/api/ms-botique/items").get_json()["items"], []
        )
        self.assertEqual(
            self.client.get("/api/admin/ms-botique/items").get_json()["items"], []
        )

    def test_item_validation_and_csrf_protection(self):
        self.assertEqual(self.sign_in().status_code, 200)
        invalid_payloads = (
            self.product(priceInr=0),
            self.product(originalPriceInr=200),
            self.product(imageUrl="http://example.com/image.jpg"),
            self.product(imageUrl="/assets/secret.txt"),
        )
        for payload in invalid_payloads:
            response = self.client.post(
                "/api/admin/ms-botique/items",
                json=payload,
                headers=self.admin_headers(),
            )
            self.assertEqual(response.status_code, 400, payload)

        csrf_failure = self.client.post(
            "/api/admin/ms-botique/items",
            json=self.product(),
            headers={"X-CSRF-Token": "invalid"},
        )
        self.assertEqual(csrf_failure.status_code, 401)

        wrong_origin = self.client.post(
            "/api/admin/ms-botique/items",
            json=self.product(),
            headers={
                "X-CSRF-Token": self.csrf_token,
                "Origin": "https://not-the-store.example",
            },
        )
        self.assertEqual(wrong_origin.status_code, 403)

    def test_admin_password_is_required_and_invalid_password_is_rejected(self):
        with patch.object(store_app, "ADMIN_PASSWORD", ""):
            unconfigured = self.client.post(
                "/api/admin/login", json={"password": "anything"}
            )
        self.assertEqual(unconfigured.status_code, 503)

        invalid = self.client.post(
            "/api/admin/login", json={"password": "not-the-password"}
        )
        self.assertEqual(invalid.status_code, 401)


if __name__ == "__main__":
    unittest.main()
