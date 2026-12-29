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

## Deploy on Render

The repository includes a Render Blueprint in `render.yaml`. In Render, choose
**New → Blueprint**, connect `munishscientist/MS_Botique`, and deploy the
`main` branch. The Blueprint uses a Starter web service with a 1 GB persistent
disk so catalogue and admin edits survive restarts. Render may require billing
details for these paid resources.

During setup, enter a strong, unique value for `BOOKING_ADMIN_PASSWORD`.
Render generates `FLASK_SECRET_KEY`; neither secret is stored in this
repository. After deployment, open the service URL shown by Render. The
customer storefront is at `/`, and the admin portal is at
`/ms-botique-admin.html`.

To monitor availability with [UptimeRobot](https://uptimerobot.com/), create an
HTTP(s) monitor for `https://YOUR-RENDER-SERVICE.onrender.com/api/health` and
expect HTTP 200. This paid service is configured to stay on; UptimeRobot is an
availability monitor, not a way to bypass Render's free-instance sleep limits.
Free Render services cannot attach persistent disks, so they are not suitable
for this SQLite-backed store.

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
