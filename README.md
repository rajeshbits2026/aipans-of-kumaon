# Aipan of Kumaon — Fresh Streamlit Project

This is a clean, independent working copy of the approved Aipan of Kumaon catalogue website. It is intended for a new Streamlit deployment; keep older folders and deployments as backups.

## Current catalogue

- Cloth Work — ₹1,200
- Glasses for Karwa Chauth — ₹400 for the priced glass designs; enquire for other displayed items
- Pooja Thalis — ₹800
- Wall Décor — the Framed Aipan Pair is ₹2,000 per pair; other framed products retain their listed prices
- MDF Coasters (set of 4) — ₹800
- Other Exclusivities — Mandala artwork, ₹1,200 (kept distinct from Kumaoni Aipan)

## Local preview

Open `index.html` in a browser, or run a local static server from this folder.

## Streamlit deployment

- Entry point: `app.py`
- Static site copy: `static/`
- Static serving setting: `.streamlit/config.toml`
- Install dependencies from `requirements.txt`

The Streamlit wrapper and static-serving path must be tested locally before creating a new Community Cloud app. Do not reuse the old GitHub repository or old Streamlit app connection.

## Admin Panel — next development stage

The planned Admin Panel will use username `Ampd`. The password will be configured privately through Streamlit secrets and will not be committed to GitHub. Product and contact changes will require persistent storage before cloud deployment; the temporary local filesystem must not be treated as durable cloud storage.

WhatsApp number remains intentionally blank until Mamta supplies the number.
