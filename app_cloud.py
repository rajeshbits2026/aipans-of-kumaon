from pathlib import Path
import hmac, json, re, uuid
from datetime import datetime, timezone
from urllib.parse import quote, urlsplit

import streamlit as st
import streamlit.components.v1 as components
from supabase import create_client
import cloudinary
import cloudinary.uploader

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
st.set_page_config(page_title="Aipan of Kumaon | Admin", page_icon="🎨", layout="wide")

def secret(section, key):
    try:
        return str(st.secrets[section][key])
    except Exception:
        return ""

SUPABASE_URL, SUPABASE_KEY = secret("supabase", "url"), secret("supabase", "key")
CLOUD_NAME = secret("cloudinary", "cloud_name")
CLOUD_KEY = secret("cloudinary", "api_key")
CLOUD_SECRET = secret("cloudinary", "api_secret")
if not all([SUPABASE_URL, SUPABASE_KEY, CLOUD_NAME, CLOUD_KEY, CLOUD_SECRET]):
    st.error("Cloud configuration is incomplete. Check [supabase] and [cloudinary] in .streamlit/secrets.toml. Never share that file.")
    st.stop()

db = create_client(SUPABASE_URL, SUPABASE_KEY)
cloudinary.config(cloud_name=CLOUD_NAME, api_key=CLOUD_KEY, api_secret=CLOUD_SECRET, secure=True)

COLLECTION_SLUGS = {
    "Cloth Work": "fabric",
    "Glasses for Karwa Chauth": "karwa-chauth-glasses",
    "Pooja Thalis": "pooja-thali",
    "Wall Décor": "wall-decor",
    "Wall Decor": "wall-decor",
    "MDF Coasters": "mdf-coasters",
    "Other Exclusivities": "other-exclusivities",
}
PAGE_FILES = {
    "home": STATIC / "index.html",
    "fabric": STATIC / "categories" / "fabric.html",
    "karwa-chauth-glasses": STATIC / "categories" / "karwa-chauth-glasses.html",
    "pooja-thali": STATIC / "categories" / "pooja-thali.html",
    "wall-decor": STATIC / "categories" / "wall-decor.html",
    "mdf-coasters": STATIC / "categories" / "mdf-coasters.html",
    "other-exclusivities": STATIC / "categories" / "other-exclusivities.html",
    "cart": STATIC / "cart.html",
    "contact": STATIC / "contact.html",
}

def now():
    return datetime.now(timezone.utc).isoformat()

def products(available_only=False):
    q = db.table("products").select("*").order("id")
    if available_only:
        q = q.eq("available", True)
    return q.execute().data or []

def collections():
    return db.table("collections").select("*").order("name").execute().data or []

def settings():
    rows = db.table("settings").select("key,value").execute().data or []
    return {r["key"]: r.get("value", "") for r in rows}

def save_settings(values):
    db.table("settings").upsert(
        [{"key": k, "value": str(v or "")} for k, v in values.items()],
        on_conflict="key"
    ).execute()

def upload_image(file, product_id=None):
    ext = Path(file.name).suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise ValueError("Use PNG, JPG, JPEG or WEBP images.")
    result = cloudinary.uploader.upload(
        file.getvalue(),
        folder="aipan-of-kumaon/products",
        public_id=f"product_{product_id or uuid.uuid4().hex}",
        overwrite=True,
        resource_type="image",
        use_filename=False,
        unique_filename=False,
    )
    url = result.get("secure_url", "")
    if not url.startswith("https://"):
        raise RuntimeError("Cloudinary did not return a secure HTTPS image URL.")
    return url

def catalogue_js():
    grouped = {slug: [] for slug in set(COLLECTION_SLUGS.values())}
    for p in products(True):
        slug = COLLECTION_SLUGS.get(p.get("collection"))
        if slug:
            grouped[slug].append({
                "id": p.get("id"),
                "name": p.get("title", ""),
                "description": p.get("description") or "",
                "price": float(p.get("price") or 0),
                "unit": p.get("unit") or "each",
                "imageUrl": p.get("image_url") or "",
            })
    return "window.AIPAN_ADMIN_PRODUCTS = " + json.dumps(grouped, ensure_ascii=False) + ";"

def config_js():
    s = settings()
    config = {
        "artistName": s.get("artist_name") or "Mamta Tewari",
        "whatsappNumber": re.sub(r"\D", "", s.get("whatsapp") or ""),
        "contactEmail": s.get("email") or "",
    }
    return "window.AIPAN_CONFIG = " + json.dumps(config, ensure_ascii=False) + ";"

def route_link(url):
    value = (url or "").strip()
    if not value or value.startswith(("#", "http://", "https://", "mailto:", "tel:", "javascript:", "data:")):
        return None
    parsed = urlsplit(value)
    path = parsed.path.replace("\\", "/")
    while path.startswith("../"):
        path = path[3:]
    path = path.lstrip("./")
    page = None
    if path in ("", "index.html"):
        page = "home"
    elif path == "cart.html":
        page = "cart"
    elif path == "contact.html":
        page = "contact"
    elif path.startswith("categories/") and path.endswith(".html"):
        page = Path(path).stem
    if page not in PAGE_FILES:
        return None
    return f"/?page={quote(page)}" + (f"#{parsed.fragment}" if parsed.fragment else "")

def github_static_asset(path):
    """Return a stable public URL for a committed static website asset."""
    value = (path or "").strip().replace("\\", "/")
    while value.startswith("../"):
        value = value[3:]
    value = value.lstrip("./")
    if not value or value.startswith(("http://", "https://", "data:", "blob:", "#")):
        return path
    if not value.startswith(("images/", "css/", "js/", "categories/")):
        return path
    return "https://raw.githubusercontent.com/rajeshbits2026/aipans-of-kumaon/main/static/" + value

def prepare_html(page):
    html = PAGE_FILES[page].read_text(encoding="utf-8")

    # Fixed artwork is committed to GitHub. Load it from the verified raw
    # content host rather than relying on Community Cloud's static-file proxy.
    def fix_static_image_attr(match):
        original = match.group("url")
        updated = github_static_asset(original)
        return match.group("prefix") + match.group("quote") + updated + match.group("quote")

    html = re.sub(
        r'(?P<prefix>\b(?:src|poster)\s*=\s*)(?P<quote>["\'])(?P<url>[^"\']+)(?P=quote)',
        fix_static_image_attr,
        html,
        flags=re.IGNORECASE,
    )
    html = html.replace("â‚¹", "₹").replace("AIPAN Â·", "AIPAN ·").replace("â€¢", "•")
    anchor_re = re.compile(r"<a\b([^>]*?)\bhref\s*=\s*([\"'])(.*?)\2([^>]*)>", re.I | re.S)
    def fix_anchor(m):
        target = route_link(m.group(3))
        if not target:
            return m.group(0)
        attrs = m.group(1) + 'href="' + target + '"' + m.group(4)
        if not re.search(r"\btarget\s*=", attrs, re.I):
            attrs += ' target="_top"'
        return "<a" + attrs + ">"
    html = anchor_re.sub(fix_anchor, html)

    base = "/app/static/categories/" if page in {
        "fabric", "karwa-chauth-glasses", "pooja-thali", "wall-decor", "mdf-coasters", "other-exclusivities"
    } else "/app/static/"
    base_tag = f'<base href="{base}">'
    head = re.search(r"<head\b[^>]*>", html, re.I)
    if head:
        html = html[:head.end()] + base_tag + html[head.end():]

    css_file = STATIC / "css" / "style.css"
    if css_file.is_file():
        css = css_file.read_text(encoding="utf-8")
        css = css.replace(
            "url('../images/kumaon-hero.png')",
            "url('https://raw.githubusercontent.com/rajeshbits2026/aipans-of-kumaon/main/static/images/kumaon-hero.png')",
        )
        css = css.replace(
            "url('images/kumaon-hero.png')",
            "url('https://raw.githubusercontent.com/rajeshbits2026/aipans-of-kumaon/main/static/images/kumaon-hero.png')",
        )
        html = re.sub(
            r'<link\b(?=[^>]*rel=["\']stylesheet["\'])(?=[^>]*href=["\'][^"\']*style\.css["\'])[^>]*>',
            lambda _m: "<style>" + css + "</style>", html, flags=re.I
        )

    script_re = re.compile(r'<script\b[^>]*src=["\']([^"\']+)["\'][^>]*>\s*</script>', re.I)
    def inline_script(m):
        name = Path(m.group(1)).name
        if name == "site-config.js":
            f = STATIC / "js" / name
            source = f.read_text(encoding="utf-8") if f.is_file() else ""
            return "<script>" + source + "\n" + config_js() + "</script>"
        if name == "admin-catalogue.js":
            return "<script>" + catalogue_js() + "</script>"
        if name == "app.js":
            f = STATIC / "js" / name
            if f.is_file():
                source = f.read_text(encoding="utf-8")
                source = source.replace('href="../contact.html"', 'href="/?page=contact" target="_top"')
                source = source.replace(
                    'src="../images/artwork/${p.image}"',
                    'src="https://raw.githubusercontent.com/rajeshbits2026/aipans-of-kumaon/main/static/images/artwork/${p.image}"',
                )
                return "<script>" + source + "</script>"
        return ""
    html = script_re.sub(inline_script, html)

    # Preserve the tested Streamlit customer-page navigation behaviour:
    # update the top-level URL, reload Streamlit, and support browser Back/Forward.
    history_script = r"""
<script>
(function () {
    try {
        if (!window.top.__aipanHistoryListenerInstalled) {
            window.top.__aipanHistoryListenerInstalled = true;
            window.top.addEventListener("popstate", function () {
                window.top.location.reload();
            });
        }
    } catch (error) {}

    document.addEventListener("click", function (event) {
        const anchor = event.target && event.target.closest
            ? event.target.closest("a[href]")
            : null;
        if (!anchor) return;

        const rawHref = anchor.getAttribute("href") || "";

        // Keep in-page links (e.g. the hero "Explore our art" button)
        // inside the embedded customer page. The <base> URL otherwise
        // makes a hash-only link resolve to /app/static/, which can return 403.
        if (rawHref.startsWith("#")) {
            const targetId = decodeURIComponent(rawHref.slice(1));
            const target = document.getElementById(targetId);
            if (target) {
                event.preventDefault();
                target.scrollIntoView({ behavior: "smooth", block: "start" });
            }
            return;
        }

        if (!rawHref.startsWith("/?page=")) return;

        event.preventDefault();
        const destination = new URL(rawHref, window.top.location.origin);

        try {
            window.top.history.pushState(
                { aipanCustomerPage: true },
                "",
                destination.pathname + destination.search + destination.hash
            );
            window.top.location.reload();
        } catch (error) {
            window.top.location.assign(destination.href);
        }
    }, true);
})();
</script>
"""
    html = re.sub(r"</body\s*>", history_script + "</body>", html, flags=re.IGNORECASE)
    if "</body>" not in html.lower():
        html += history_script
    return html

st.markdown("""
<style>
.stApp {background:#fffaf2}
.stApp [data-testid="stSidebar"] {background:#f5eee3}
h1,h2,h3 {font-family:Georgia,serif;color:#741521}
div.stButton > button[kind="primary"],button[kind="primaryFormSubmit"] {background:#741521;border-color:#741521}
</style>
""", unsafe_allow_html=True)
st.sidebar.markdown("## Aipan of Kumaon")
st.sidebar.caption("The Art of Kumaon · by Mamta Tewari")
section = st.sidebar.radio("Navigate", ["Customer Website", "Admin Panel"], index=0)

if section == "Customer Website":
    page = str(st.query_params.get("page", "home"))
    if page not in PAGE_FILES:
        page = "home"
    if PAGE_FILES[page].is_file():
        components.html(prepare_html(page), height=2200, scrolling=True)
    else:
        st.error(f"Customer page not found: {PAGE_FILES[page]}")

else:
    st.title("Admin Panel")
    st.write("Private management workspace for Aipan of Kumaon.")
    username_expected = secret("admin", "username") or "Ampd"
    password_expected = secret("admin", "password")
    if not password_expected:
        st.error("Admin password is not configured in [admin] secrets.")
        st.stop()
    if "admin_authenticated" not in st.session_state:
        st.session_state.admin_authenticated = False
    if not st.session_state.admin_authenticated:
        with st.form("admin_login"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            login = st.form_submit_button("Sign in", type="primary")
        if login:
            if hmac.compare_digest(username, username_expected) and hmac.compare_digest(password, password_expected):
                st.session_state.admin_authenticated = True
                st.rerun()
            st.error("The username or password is incorrect.")
        st.stop()

    top = st.columns([5, 1])
    top[0].success(f"Signed in as {username_expected}")
    if top[1].button("Sign out"):
        st.session_state.admin_authenticated = False
        st.rerun()

    ps, cs = products(), collections()
    metrics = st.columns(3)
    metrics[0].metric("Products", len(ps))
    metrics[1].metric("Available", sum(bool(p.get("available")) for p in ps))
    metrics[2].metric("Active collections", sum(bool(c.get("active")) for c in cs))
    tabs = st.tabs(["Products", "Collections", "Contact & WhatsApp", "Data & backup"])

    with tabs[0]:
        st.subheader("Product management")
        ps, cs = products(), collections()
        if ps:
            labels = {f"#{p['id']} · {p['title']} ({p['collection']})": p["id"] for p in ps}
            selected = st.selectbox("Select a product to edit", list(labels))
            p = next(x for x in ps if x["id"] == labels[selected])
            with st.form("edit_product"):
                title = st.text_input("Product name", value=p.get("title", ""))
                names = [c["name"] for c in cs]
                ci = names.index(p["collection"]) if p["collection"] in names else 0
                collection = st.selectbox("Collection", names, index=ci)
                description = st.text_area("Description", value=p.get("description") or "")
                c1, c2 = st.columns(2)
                price = c1.number_input("Price (₹)", min_value=0.0, value=float(p.get("price") or 0), step=50.0)
                unit = c2.text_input("Price unit", value=p.get("unit") or "each")
                available = st.checkbox("Available for customers", value=bool(p.get("available", True)))
                save = st.form_submit_button("Save product", type="primary")
            if p.get("image_url"):
                st.image(p["image_url"], caption=p["title"], width=300)
            else:
                st.info("No photograph is linked to this product.")
            replacement = st.file_uploader("Replace product photograph (optional)", type=["png", "jpg", "jpeg", "webp"], key=f"replace_{p['id']}")
            if save:
                if not title.strip():
                    st.error("Enter a product name.")
                else:
                    update = {
                        "title": title.strip(), "collection": collection,
                        "description": description, "price": price,
                        "unit": unit.strip() or "each", "available": bool(available),
                        "updated_at": now(),
                    }
                    if replacement is not None:
                        with st.spinner("Uploading replacement photograph..."):
                            update["image_url"] = upload_image(replacement, p["id"])
                    db.table("products").update(update).eq("id", p["id"]).execute()
                    st.success("Product updated in the cloud catalogue.")
                    st.rerun()
            if st.button("Delete selected product"):
                db.table("products").delete().eq("id", p["id"]).execute()
                st.success("Product deleted from the cloud catalogue.")
                st.rerun()
        else:
            st.info("No products have been added yet.")

        st.markdown("---")
        st.markdown("#### Add a product")
        with st.form("add_product", clear_on_submit=True):
            new_title = st.text_input("Product name")
            names = [c["name"] for c in cs]
            new_collection = st.selectbox("Collection", names)
            new_description = st.text_area("Description")
            c1, c2 = st.columns(2)
            new_price = c1.number_input("Price (₹)", min_value=0.0, value=0.0, step=50.0)
            new_unit = c2.text_input("Price unit", value="each")
            new_available = st.checkbox("Available for customers", value=True)
            add = st.form_submit_button("Add product", type="primary")
        new_image = st.file_uploader("Product photograph", type=["png", "jpg", "jpeg", "webp"], key="new_photo")
        if add:
            if not new_title.strip():
                st.error("Enter a product name.")
            elif new_image is None:
                st.error("Please select a product photograph.")
            else:
                with st.spinner("Uploading photograph and saving product..."):
                    image_url = upload_image(new_image)
                    db.table("products").insert({
                        "title": new_title.strip(), "collection": new_collection,
                        "description": new_description, "price": new_price,
                        "unit": new_unit.strip() or "each", "image_url": image_url,
                        "available": bool(new_available), "updated_at": now(),
                    }).execute()
                st.success("Product added to the cloud catalogue.")
                st.rerun()

    with tabs[1]:
        st.subheader("Collection management")
        for c in collections():
            with st.expander(c["name"]):
                with st.form(f"collection_{c['name']}"):
                    desc = st.text_area("Description", value=c.get("description") or "", key=f"desc_{c['name']}")
                    active = st.checkbox("Show this collection as active", value=bool(c.get("active", True)), key=f"active_{c['name']}")
                    save_collection = st.form_submit_button("Save collection")
                if save_collection:
                    db.table("collections").update({"description": desc, "active": bool(active)}).eq("name", c["name"]).execute()
                    st.success("Collection settings saved.")
                    st.rerun()
        st.caption("The six approved collection names are retained. Collection removal is disabled.")

    with tabs[2]:
        st.subheader("Contact and WhatsApp settings")
        s = settings()
        with st.form("contact_settings"):
            artist = st.text_input("Artist / business name", value=s.get("artist_name", "Mamta Tewari"))
            phone = st.text_input("Contact phone", value=s.get("phone", ""))
            whatsapp = st.text_input("WhatsApp number (include country code)", value=s.get("whatsapp", ""))
            email = st.text_input("Email address", value=s.get("email", ""))
            location = st.text_input("Location", value=s.get("location", ""))
            message = st.text_area("Pre-filled WhatsApp enquiry message", value=s.get("enquiry_message", ""))
            save_contact = st.form_submit_button("Save contact settings", type="primary")
        if save_contact:
            save_settings({"artist_name": artist, "phone": phone, "whatsapp": whatsapp, "email": email, "location": location, "enquiry_message": message})
            st.success("Contact settings saved to Supabase.")
            st.rerun()

    with tabs[3]:
        st.subheader("Cloud catalogue and backup")
        st.success("Catalogue records are stored in Supabase; product photographs are stored in Cloudinary.")
        export = {"exported_at": now(), "products": products(), "collections": collections(), "settings": settings()}
        st.download_button(
            "Download cloud catalogue backup (JSON)",
            data=json.dumps(export, ensure_ascii=False, indent=2).encode("utf-8"),
            file_name="aipan_cloud_catalogue_backup.json",
            mime="application/json",
        )
        st.caption("The export contains catalogue records and image URLs, not image binaries. Never commit secrets.toml to GitHub.")

st.divider()
st.caption("Aipan of Kumaon · Handcrafted with devotion · Inspired by Kumaon's timeless traditions")
