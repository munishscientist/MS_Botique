# MS_Botique

A small, responsive storefront for MS_Botique featuring organic mehndi,
mehndi clips, bangles, and indoor plants. The public profile is
[@ms_botique_official](https://www.instagram.com/ms_botique_official/).

## Run locally

Use Python 3.10 or later:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:BOOKING_ADMIN_PASSWORD = "choose-a-strong-password"
$env:FLASK_SECRET_KEY = "choose-a-long-random-secret"
python backend\app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) for the storefront and
[http://127.0.0.1:5000/ms-botique-admin.html](http://127.0.0.1:5000/ms-botique-admin.html)
for the store admin. Keep both secrets server-side; never add them to source
control. SQLite data is stored in `instance/ms_botique.sqlite3`.

## Store management

The admin signs in with the server's `BOOKING_ADMIN_PASSWORD`. It can add,
edit, publish, unpublish, feature, order, and delete products and journal posts.
Product entries include INR pricing and an optional original price. Photos can
use HTTPS image links or the supplied local MS_Botique artwork. Admin changes
are saved in the website database behind same-origin and CSRF protections.
Journal posts are storefront content and do not publish to or edit Instagram.
The Homepage & contact details panel updates the public hero heading and
description, plus optional phone, WhatsApp, email, and location details. Contact
fields are blank by default and only appear publicly after the owner fills them in.

The starting product prices and social captions are clearly labeled sample
content. Replace them with confirmed catalogue details before promoting the
store. This site provides an inquiry bag that links to Instagram; it does not
process payments or orders.

## Verification

Run the backend API tests with:

```powershell
python -m unittest discover -s backend\tests -v
```
