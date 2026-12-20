# Aipan of Kumaon — Admin workspace (Stage 2)

Run locally from this folder with `python -m streamlit run app.py`.

Admin credentials are read from `.streamlit/secrets.toml` and must never be committed to GitHub.

This stage includes local product CRUD, image uploads, collection descriptions/active flags, contact and WhatsApp settings, and a downloadable SQLite backup. Data is stored under `data/` on this computer.

**Cloud note:** local SQLite and local uploads are not durable storage on Streamlit Community Cloud. Before public deployment, connect a managed persistent database and object/image storage, then migrate the local data.
