from datetime import datetime, timezone
import re
from urllib.parse import urlsplit
from uuid import uuid4

from flask import jsonify, request


def register_ms_botique(app, booking_connection, require_admin):
    setting_keys = {
        "heroTitle": "hero_title",
        "heroAccent": "hero_accent",
        "heroDescription": "hero_description",
        "contactPhone": "contact_phone",
        "contactWhatsApp": "contact_whatsapp",
        "contactEmail": "contact_email",
        "contactLocation": "contact_location",
    }

    def store_settings():
        connection = booking_connection()
        try:
            values = dict(connection.execute(
                "SELECT setting_key, setting_value FROM ms_botique_settings"
            ).fetchall())
            return {name: values.get(key, "") for name, key in setting_keys.items()}
        finally:
            connection.close()

    def item_payload(row):
        return {
            "id": row["id"],
            "kind": row["kind"],
            "title": row["title"],
            "description": row["description"],
            "priceInr": row["price_inr"],
            "originalPriceInr": row["original_price_inr"],
            "imageUrl": row["image_url"],
            "category": row["category"],
            "isPublished": bool(row["is_published"]),
            "isFeatured": bool(row["is_featured"]),
            "sortOrder": row["sort_order"],
            "isSample": bool(row["is_sample"]),
        }

    def validate_item(payload):
        if not isinstance(payload, dict):
            return None, "Submit the item as a JSON object."

        kind = payload.get("kind")
        if not isinstance(kind, str) or kind not in {"product", "post"}:
            return None, "Choose a product or an Instagram post."

        title = payload.get("title")
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 120:
            return None, "Title must be between 1 and 120 characters."

        description = payload.get("description", "")
        if not isinstance(description, str) or len(description.strip()) > 1200:
            return None, "Description must be 1,200 characters or fewer."

        category = payload.get("category", "New")
        if not isinstance(category, str) or not 1 <= len(category.strip()) <= 48:
            return None, "Category must be between 1 and 48 characters."

        image_url = payload.get("imageUrl", "")
        if not isinstance(image_url, str) or len(image_url) > 2048:
            return None, "Image URL must be 2,048 characters or fewer."
        image_url = image_url.strip()
        if image_url:
            if image_url.startswith("/"):
                if not re.fullmatch(
                    r"/assets/images/ms-botique-[a-z0-9-]+\.(?:svg|png|jpe?g|webp)",
                    image_url,
                    re.IGNORECASE,
                ):
                    return None, "Local photos must be MS_Botique image assets."
            else:
                try:
                    parsed_image_url = urlsplit(image_url)
                except ValueError:
                    return None, "Enter a valid HTTPS image URL."
                if (
                    parsed_image_url.scheme != "https"
                    or not parsed_image_url.hostname
                    or parsed_image_url.username
                    or parsed_image_url.password
                ):
                    return None, "Image URL must use HTTPS and include a valid host."

        price = payload.get("priceInr")
        original_price = payload.get("originalPriceInr")
        if kind == "product":
            if isinstance(price, bool) or not isinstance(price, int) or not 1 <= price <= 10_000_000:
                return None, "Product price must be an amount from ₹1 to ₹1,00,00,000."
            if original_price is not None and (
                isinstance(original_price, bool)
                or not isinstance(original_price, int)
                or not price < original_price <= 10_000_000
            ):
                return None, "Original price must be greater than the product price."
        else:
            price = None
            original_price = None

        is_published = payload.get("isPublished", False)
        is_featured = payload.get("isFeatured", False)
        if not isinstance(is_published, bool) or not isinstance(is_featured, bool):
            return None, "Published and featured must be true or false."

        sort_order = payload.get("sortOrder", 0)
        if (
            isinstance(sort_order, bool)
            or not isinstance(sort_order, int)
            or not 0 <= sort_order <= 10_000
        ):
            return None, "Display order must be a whole number from 0 to 10,000."

        return {
            "kind": kind,
            "title": title.strip(),
            "description": description.strip(),
            "price": price,
            "original_price": original_price,
            "image_url": image_url,
            "category": category.strip(),
            "is_published": is_published,
            "is_featured": is_featured,
            "sort_order": sort_order,
        }, None

    def list_items(published_only):
        connection = booking_connection()
        try:
            visibility = "WHERE is_published = TRUE" if published_only else ""
            rows = connection.execute(
                f"""SELECT id, kind, title, description, price_inr,
                           original_price_inr, image_url, category,
                           is_published, is_featured, sort_order, is_sample
                    FROM ms_botique_items {visibility}
                    ORDER BY is_featured DESC, sort_order ASC, updated_at DESC"""
            ).fetchall()
            return [item_payload(row) for row in rows]
        finally:
            connection.close()

    @app.get("/api/ms-botique/items")
    def get_ms_botique_items():
        response = jsonify({
            "items": list_items(published_only=True),
            "settings": store_settings(),
        })
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/admin/ms-botique/settings")
    def get_admin_ms_botique_settings():
        denied = require_admin()
        if denied:
            return denied
        response = jsonify({"settings": store_settings()})
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.put("/api/admin/ms-botique/settings")
    def update_admin_ms_botique_settings():
        denied = require_admin()
        if denied:
            return denied
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Submit the storefront settings as a JSON object."}), 400

        limits = {
            "heroTitle": 90,
            "heroAccent": 90,
            "heroDescription": 500,
            "contactPhone": 40,
            "contactWhatsApp": 40,
            "contactEmail": 254,
            "contactLocation": 160,
        }
        fields = {}
        for name, maximum in limits.items():
            value = payload.get(name)
            if not isinstance(value, str) or len(value.strip()) > maximum:
                return jsonify({"error": f"{name} must be {maximum} characters or fewer."}), 400
            value = value.strip()
            if name in {"heroTitle", "heroAccent", "heroDescription"} and not value:
                return jsonify({"error": f"{name} cannot be empty."}), 400
            if name in {"contactPhone", "contactWhatsApp"} and value and not re.fullmatch(
                r"\+?[0-9().\-\s]+", value
            ):
                return jsonify({"error": f"{name} can only contain phone number characters."}), 400
            if name in {"contactPhone", "contactWhatsApp"} and value and not any(
                character.isdigit() for character in value
            ):
                return jsonify({"error": f"{name} must include a phone number."}), 400
            if name == "contactEmail" and value and not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+", value
            ):
                return jsonify({"error": "Enter a valid contact email address."}), 400
            fields[name] = value

        connection = booking_connection()
        try:
            connection.executemany(
                """INSERT INTO ms_botique_settings (setting_key, setting_value)
                   VALUES (?, ?)
                   ON CONFLICT(setting_key) DO UPDATE SET
                       setting_value = excluded.setting_value""",
                [(setting_keys[name], value) for name, value in fields.items()],
            )
            connection.commit()
        finally:
            connection.close()
        return jsonify({"settings": fields})

    @app.get("/api/admin/ms-botique/items")
    def get_admin_ms_botique_items():
        denied = require_admin()
        if denied:
            return denied
        response = jsonify({"items": list_items(published_only=False)})
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.post("/api/admin/ms-botique/items")
    def create_admin_ms_botique_item():
        denied = require_admin()
        if denied:
            return denied
        fields, error = validate_item(request.get_json(silent=True))
        if error:
            return jsonify({"error": error}), 400

        now = datetime.now(timezone.utc).isoformat()
        item_id = uuid4().hex
        connection = booking_connection()
        try:
            connection.execute(
                """INSERT INTO ms_botique_items
                   (id, kind, title, description, price_inr, original_price_inr,
                    image_url, category, is_published, is_featured, sort_order,
                    is_sample, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, FALSE, ?, ?)""",
                (
                    item_id,
                    fields["kind"],
                    fields["title"],
                    fields["description"],
                    fields["price"],
                    fields["original_price"],
                    fields["image_url"],
                    fields["category"],
                    fields["is_published"],
                    fields["is_featured"],
                    fields["sort_order"],
                    now,
                    now,
                ),
            )
            connection.commit()
            row = connection.execute(
                """SELECT id, kind, title, description, price_inr,
                          original_price_inr, image_url, category, is_published,
                          is_featured, sort_order, is_sample
                   FROM ms_botique_items WHERE id = ?""",
                (item_id,),
            ).fetchone()
            return jsonify({"item": item_payload(row)}), 201
        finally:
            connection.close()

    @app.put("/api/admin/ms-botique/items/<item_id>")
    def update_admin_ms_botique_item(item_id):
        denied = require_admin()
        if denied:
            return denied
        fields, error = validate_item(request.get_json(silent=True))
        if error:
            return jsonify({"error": error}), 400

        connection = booking_connection()
        try:
            updated = connection.execute(
                """UPDATE ms_botique_items
                   SET kind = ?, title = ?, description = ?, price_inr = ?,
                       original_price_inr = ?, image_url = ?, category = ?,
                       is_published = ?, is_featured = ?, sort_order = ?,
                       is_sample = FALSE, updated_at = ?
                   WHERE id = ?""",
                (
                    fields["kind"],
                    fields["title"],
                    fields["description"],
                    fields["price"],
                    fields["original_price"],
                    fields["image_url"],
                    fields["category"],
                    fields["is_published"],
                    fields["is_featured"],
                    fields["sort_order"],
                    datetime.now(timezone.utc).isoformat(),
                    item_id,
                ),
            )
            if updated.rowcount == 0:
                return jsonify({"error": "That item no longer exists."}), 404
            connection.commit()
            row = connection.execute(
                """SELECT id, kind, title, description, price_inr,
                          original_price_inr, image_url, category, is_published,
                          is_featured, sort_order, is_sample
                   FROM ms_botique_items WHERE id = ?""",
                (item_id,),
            ).fetchone()
            return jsonify({"item": item_payload(row)})
        finally:
            connection.close()

    @app.delete("/api/admin/ms-botique/items/<item_id>")
    def delete_admin_ms_botique_item(item_id):
        denied = require_admin()
        if denied:
            return denied
        connection = booking_connection()
        try:
            deleted = connection.execute(
                "DELETE FROM ms_botique_items WHERE id = ?", (item_id,)
            )
            if deleted.rowcount == 0:
                return jsonify({"error": "That item no longer exists."}), 404
            connection.commit()
            return jsonify({"deleted": True})
        finally:
            connection.close()
