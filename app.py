from pathlib import Path
import hmac
import mimetypes
import re
import sqlite3
import uuid
from datetime import datetime, timezone

import streamlit as st
import streamlit.components.v1 as components


# Ensure Windows/Streamlit serves static JavaScript and CSS with correct MIME types.
mimetypes.add_type("text/html", ".html")
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/javascript", ".js", strict=False)
mimetypes.add_type("text/css", ".css")


# ---------------------------------------------------------------------
# Project paths and local storage
# ---------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
DATA = ROOT / "data"
DB = DATA / "aipan_catalogue.db"
UPLOADS = DATA / "product_images"

DATA.mkdir(parents=True, exist_ok=True)
UPLOADS.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------
# Approved collections
# ---------------------------------------------------------------------

COLLECTIONS = [
    ("Cloth Work", "Hand-painted Aipan designs on decorative textile pieces."),
    ("Glasses for Karwa Chauth", "Festive glasses and coordinated Karwa Chauth accessories."),
    ("Pooja Thalis", "Hand-painted thalis with traditional and auspicious designs."),
    ("Wall Décor", "Framed Aipan compositions for homes and special spaces."),
    ("MDF Coasters", "Decorative MDF coaster sets with Aipan-inspired motifs."),
    ("Other Exclusivities", "Distinctive creations beyond Aipan, including Mandala artwork."),
]


def timestamp_now() -> str:
    """Return a timezone-aware timestamp."""
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------
# Database functions
# ---------------------------------------------------------------------

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with connect() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                collection TEXT NOT NULL,
                description TEXT DEFAULT '',
                price REAL NOT NULL DEFAULT 0,
                unit TEXT DEFAULT 'each',
                image_path TEXT DEFAULT '',
                available INTEGER NOT NULL DEFAULT 1,
                updated_at TEXT NOT NULL
            )
            """
        )

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS collections (
                name TEXT PRIMARY KEY,
                description TEXT NOT NULL DEFAULT '',
                active INTEGER NOT NULL DEFAULT 1
            )
            """
        )

        con.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL DEFAULT ''
            )
            """
        )

        for name, description in COLLECTIONS:
            con.execute(
                """
                INSERT OR IGNORE INTO collections(name, description)
                VALUES (?, ?)
                """,
                (name, description),
            )

        defaults = {
            "artist_name": "Mamta Tewari",
            "phone": "",
            "whatsapp": "",
            "email": "",
            "location": "Kumaon, Uttarakhand, India",
            "enquiry_message": "Hello, I would like to enquire about your artwork.",
        }

        for key, value in defaults.items():
            con.execute(
                "INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)",
                (key, value),
            )


init_db()


def write_customer_catalogue_script():
    """Publish Admin Panel products for the static customer catalogue.

    Product photos are embedded as data URLs so uploads stored outside the
    static directory can still be displayed by the customer-facing pages.
    """
    import base64
    import json
    import mimetypes

    collection_slugs = {
        "Cloth Work": "fabric",
        "Glasses for Karwa Chauth": "karwa-chauth-glasses",
        "Pooja Thalis": "pooja-thali",
        "Wall Décor": "wall-decor",
        "Wall Decor": "wall-decor",
        "MDF Coasters": "mdf-coasters",
        "Other Exclusivities": "other-exclusivities",
    }

    published = {slug: [] for slug in collection_slugs.values()}
    with connect() as con:
        rows = con.execute(
            "SELECT * FROM products WHERE available = 1 ORDER BY id"
        ).fetchall()

    for row in rows:
        slug = collection_slugs.get(row["collection"])
        if not slug:
            continue

        image_url = ""
        image_path = ROOT / row["image_path"] if row["image_path"] else None
        if image_path and image_path.is_file():
            mime = mimetypes.guess_type(image_path.name)[0] or "image/jpeg"
            encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
            image_url = f"data:{mime};base64,{encoded}"

        published[slug].append({
            "id": row["id"],
            "name": row["title"],
            "description": row["description"] or "",
            "price": float(row["price"]),
            "unit": row["unit"] or "each",
            "imageUrl": image_url,
        })

    output = STATIC / "js" / "admin-catalogue.js"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        "window.AIPAN_ADMIN_PRODUCTS = "
        + json.dumps(published, ensure_ascii=False)
        + ";\n",
        encoding="utf-8",
    )


write_customer_catalogue_script()


# ---------------------------------------------------------------------
# Streamlit page configuration and styling
# ---------------------------------------------------------------------

st.set_page_config(
    page_title="Aipan of Kumaon | Admin",
    page_icon="🎨",
    layout="wide",
)

st.markdown(
    """
    <style>
        .stApp {
            background: #fffaf2;
        }

        .stApp [data-testid="stSidebar"] {
            background: #f5eee3;
        }

        h1, h2, h3 {
            font-family: Georgia, serif;
            color: #741521;
        }

        div.stButton > button[kind="primary"],
        button[kind="primaryFormSubmit"] {
            background: #741521;
            border-color: #741521;
        }

        .small-note {
            color: #74675e;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.sidebar.markdown("## Aipan of Kumaon")
st.sidebar.caption("The Art of Kumaon · by Mamta Tewari")

section = st.sidebar.radio(
    "Navigate",
    ["Customer Website", "Admin Panel"],
    index=0,
)


# ---------------------------------------------------------------------
# Customer-facing website: Streamlit-managed multi-page navigation
# ---------------------------------------------------------------------

import json
from urllib.parse import quote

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

PAGE_TITLES = {
    "home": "Aipan of Kumaon",
    "fabric": "Cloth Work",
    "karwa-chauth-glasses": "Glasses for Karwa Chauth",
    "pooja-thali": "Pooja Thalis",
    "wall-decor": "Wall Décor",
    "mdf-coasters": "MDF Coasters",
    "other-exclusivities": "Other Exclusivities",
    "cart": "Your Cart",
    "contact": "Contact Mamta",
}


def _route_for_static_link(raw_url: str) -> str | None:
    """Map a static-site link to a Streamlit-managed customer page."""
    from urllib.parse import urlsplit

    value = raw_url.strip()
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

    fragment = f"#{parsed.fragment}" if parsed.fragment else ""
    return f"/?page={quote(page)}{fragment}"


def _rewrite_customer_links(html_text: str) -> str:
    """Route internal customer-site links through Streamlit page selection.

    Static HTML files under /app/static are served as file content by
    Streamlit, so links to those files must not navigate to the static URL.
    Instead, route them to the current Streamlit app with ?page=..., using
    top-level navigation after an explicit customer click.
    """
    anchor_pattern = re.compile(
        r'''<a\b(?P<before>[^>]*?)\bhref\s*=\s*(?P<quote>["'])(?P<url>.*?)(?P=quote)(?P<after>[^>]*)>''',
        re.IGNORECASE | re.DOTALL,
    )

    def replace_anchor(match):
        routed_url = _route_for_static_link(match.group("url"))
        if not routed_url:
            return match.group(0)

        attributes = (
            match.group("before")
            + 'href="' + routed_url + '"'
            + match.group("after")
        )
        # Navigate the top-level browser window in the SAME tab. Using
        # _blank creates a fresh tab with no Back history; leaving _self
        # would navigate only inside Streamlit's embedded component frame.
        if re.search(r"\btarget\s*=", attributes, re.IGNORECASE):
            attributes = re.sub(
                r"\btarget\s*=\s*([\"'])[^\"']*\1",
                'target="_top"',
                attributes,
                flags=re.IGNORECASE,
            )
        else:
            attributes += ' target="_top"'

        if re.search(r"\brel\s*=", attributes, re.IGNORECASE):
            attributes = re.sub(
                r"\brel\s*=\s*([\"'])[^\"']*\1",
                'rel="noopener noreferrer"',
                attributes,
                flags=re.IGNORECASE,
            )
        else:
            attributes += ' rel="noopener noreferrer"'

        return "<a" + attributes + ">"

    return anchor_pattern.sub(replace_anchor, html_text)


def _customer_settings_script() -> str:
    with connect() as con:
        settings = {row["key"]: row["value"] for row in con.execute("SELECT * FROM settings").fetchall()}
    config = {
        "artistName": settings.get("artist_name") or "Mamta Tewari",
        "whatsappNumber": re.sub(r"\D", "", settings.get("whatsapp") or ""),
        "contactEmail": settings.get("email") or "",
    }
    return "window.AIPAN_CONFIG = " + json.dumps(config, ensure_ascii=False) + ";"


def _prepare_customer_html(page_key: str) -> str:
    """Load one approved HTML page and inline its CSS/JS for reliable rendering."""
    page_file = PAGE_FILES[page_key]
    html_text = page_file.read_text(encoding="utf-8")

    # Fix a few legacy UTF-8 mojibake sequences in the source pages.
    html_text = html_text.replace("â‚¹", "₹").replace("AIPAN Â·", "AIPAN ·").replace("â€¢", "•")

    # Rewrite internal navigation so links are routed by Streamlit, not served
    # as raw .html files by Streamlit's static-file handler.
    html_text = _rewrite_customer_links(html_text)

    # A page-specific base URL preserves the original relative image paths.
    base_path = "/app/static/categories/" if page_key in {
        "fabric", "karwa-chauth-glasses", "pooja-thali", "wall-decor", "mdf-coasters", "other-exclusivities"
    } else "/app/static/"
    base_tag = f'<base href="http://localhost:8501{base_path}">'
    head_match = re.search(r"<head\b[^>]*>", html_text, re.IGNORECASE)
    if head_match:
        insert_at = head_match.end()
        html_text = html_text[:insert_at] + base_tag + html_text[insert_at:]
    else:
        html_text = "<!doctype html><html><head>" + base_tag + "</head><body>" + html_text + "</body></html>"

    # Inline CSS. The hero image is given an absolute Streamlit static URL.
    css_file = STATIC / "css" / "style.css"
    if css_file.is_file():
        css_text = css_file.read_text(encoding="utf-8")
        css_text = css_text.replace("url('../images/kumaon-hero.png')", "url('/app/static/images/kumaon-hero.png')")
        css_text = css_text.replace("url('images/kumaon-hero.png')", "url('/app/static/images/kumaon-hero.png')")
        style_tag = "<style>\n" + css_text + "\n</style>"
        html_text = re.sub(
            r'<link\b(?=[^>]*rel=[\"\']stylesheet[\"\'])(?=[^>]*href=[\"\'][^\"\']*style\.css[\"\'])[^>]*>',
            lambda _m: style_tag,
            html_text,
            flags=re.IGNORECASE,
        )

    # Inline scripts in source order. This avoids static .js MIME-type issues.
    script_pattern = re.compile(r'<script\b[^>]*src=[\"\']([^\"\']+)[\"\'][^>]*>\s*</script>', re.IGNORECASE)

    def inline_script(match):
        src = match.group(1)
        filename = Path(src).name
        if filename == "site-config.js":
            source_text = (STATIC / "js" / "site-config.js").read_text(encoding="utf-8") if (STATIC / "js" / "site-config.js").is_file() else ""
            return "<script>\n" + source_text + "\n" + _customer_settings_script() + "\n</script>"
        if filename in ("admin-catalogue.js", "app.js"):
            script_file = STATIC / "js" / filename
            if script_file.is_file():
                source_text = script_file.read_text(encoding="utf-8")
                # Product-card enquiry links must route back through Streamlit.
                source_text = source_text.replace('href="../contact.html"', 'href="/?page=contact" target="_top" rel="noopener noreferrer"')
                return "<script>\n" + source_text + "\n</script>"
        return ""

    html_text = script_pattern.sub(inline_script, html_text)

    # Streamlit may update query parameters with replaceState during reruns.
    # Explicitly create a top-level browser-history entry for each internal
    # customer-page click, then reload the app at that URL. This makes Chrome
    # Back/Forward work across customer pages while leaving Admin Panel logic
    # unchanged.
    history_script = r"""
<script>
(function () {
    // Browser Back/Forward changes the top-level URL but does not necessarily
    // trigger a Streamlit rerun. Reload the app when either history event fires
    // so Streamlit reads the page= value from the restored URL.
    try {
        if (!window.top.__aipanHistoryListenerInstalled) {
            window.top.__aipanHistoryListenerInstalled = true;
            window.top.addEventListener("popstate", function () {
                window.top.location.reload();
            });
        }
    } catch (error) {
        // If top-window access is restricted, ordinary link navigation remains
        // available as a fallback.
    }
    
    document.addEventListener("click", function (event) {
        const anchor = event.target && event.target.closest
            ? event.target.closest("a[href]")
            : null;
        if (!anchor) return;

        const rawHref = anchor.getAttribute("href") || "";

        // Handle in-page links such as #story and #collections.
        if (rawHref.startsWith("#")) {
            const target = document.getElementById(rawHref.substring(1));
            if (target) {
                event.preventDefault();
                target.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });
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
            // Fallback to ordinary top-level navigation if history access
            // is restricted by the browser's iframe sandbox.
            window.top.location.assign(destination.href);
        }
    }, true);
})();
</script>
"""
    html_text = re.sub(r"</body\s*>", history_script + "</body>", html_text, flags=re.IGNORECASE)
    if "</body>" not in html_text.lower():
        html_text += history_script

    return html_text


if section == "Customer Website":
    page_key = str(st.query_params.get("page", "home"))
    if page_key not in PAGE_FILES:
        page_key = "home"

    selected_file = PAGE_FILES[page_key]
    if selected_file.is_file():
        rendered_html = _prepare_customer_html(page_key)
        components.html(
            rendered_html,
            height=2200,
            scrolling=True,
        )
    else:
        st.error(f"The customer page could not be found: {selected_file}")

# ---------------------------------------------------------------------
# Private Admin Panel
# ---------------------------------------------------------------------

if section != "Customer Website":
    st.title("Admin Panel")
    st.write("Private management workspace for Aipan of Kumaon.")

    try:
        configured_user = st.secrets["admin"]["username"]
        configured_password = st.secrets["admin"]["password"]
    except Exception:
        configured_user = "Ampd"
        configured_password = ""

    if not configured_password:
        st.error(
            "Admin password is not configured. Add [admin], username and "
            "password to .streamlit/secrets.toml."
        )
        st.stop()

    if "admin_authenticated" not in st.session_state:
        st.session_state.admin_authenticated = False

    if not st.session_state.admin_authenticated:
        with st.form("admin_login"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            login_clicked = st.form_submit_button("Sign in", type="primary")

        if login_clicked:
            valid_username = hmac.compare_digest(
                username,
                str(configured_user),
            )
            valid_password = hmac.compare_digest(
                password,
                str(configured_password),
            )

            if valid_username and valid_password:
                st.session_state.admin_authenticated = True
                st.rerun()
            else:
                st.error("The username or password is incorrect.")

        st.stop()

    top = st.columns([5, 1])
    top[0].success(f"Signed in as {configured_user}")

    if top[1].button("Sign out"):
        st.session_state.admin_authenticated = False
        st.rerun()

    with connect() as con:
        product_count = con.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        available_count = con.execute(
            "SELECT COUNT(*) FROM products WHERE available = 1"
        ).fetchone()[0]

        collection_count = con.execute(
            "SELECT COUNT(*) FROM collections WHERE active = 1"
        ).fetchone()[0]

    st.subheader("Management dashboard")

    metrics = st.columns(3)
    metrics[0].metric("Products", product_count)
    metrics[1].metric("Available", available_count)
    metrics[2].metric("Active collections", collection_count)

    tabs = st.tabs(
        ["Products", "Collections", "Contact & WhatsApp", "Data & backup"]
    )


    # -----------------------------------------------------------------
    # Products tab
    # -----------------------------------------------------------------

    with tabs[0]:
        st.subheader("Product management")

        with connect() as con:
            rows = con.execute(
                "SELECT * FROM products ORDER BY id DESC"
            ).fetchall()

        if rows:
            labels = {
                f"#{row['id']} · {row['title']} ({row['collection']})":
                row["id"]
                for row in rows
            }

            chosen_label = st.selectbox(
                "Select a product to edit",
                list(labels),
            )

            selected_id = labels[chosen_label]
            product = next(row for row in rows if row["id"] == selected_id)

            with st.form("edit_product"):
                title = st.text_input(
                    "Product name",
                    value=product["title"],
                )

                collection_names = [item[0] for item in COLLECTIONS]
                current_collection_index = (
                    collection_names.index(product["collection"])
                    if product["collection"] in collection_names
                    else 0
                )

                collection = st.selectbox(
                    "Collection",
                    collection_names,
                    index=current_collection_index,
                )

                description = st.text_area(
                    "Description",
                    value=product["description"],
                )

                price_col, unit_col = st.columns(2)

                price = price_col.number_input(
                    "Price (₹)",
                    min_value=0.0,
                    value=float(product["price"]),
                    step=50.0,
                )

                unit = unit_col.text_input(
                    "Price unit",
                    value=product["unit"],
                )

                available = st.checkbox(
                    "Available for customers",
                    value=bool(product["available"]),
                )

                save_product = st.form_submit_button(
                    "Save product",
                    type="primary",
                )

            # Existing photograph preview
            current_image = product["image_path"]
            current_image_file = ROOT / current_image if current_image else None

            if current_image_file and current_image_file.is_file():
                st.image(
                    str(current_image_file),
                    caption=product["title"],
                    width=300,
                )
            else:
                st.info("No saved photograph is linked to this product.")

            replacement_image = st.file_uploader(
                "Replace product photograph (optional)",
                type=["png", "jpg", "jpeg", "webp"],
                key=f"replace_{product['id']}",
            )

            if save_product:
                image_path = product["image_path"]

                if replacement_image is not None:
                    suffix = (
                        Path(replacement_image.name).suffix.lower() or ".png"
                    )
                    filename = f"{uuid.uuid4().hex}{suffix}"
                    destination = UPLOADS / filename
                    destination.write_bytes(replacement_image.getvalue())
                    image_path = f"data/product_images/{filename}"

                with connect() as con:
                    con.execute(
                        """
                        UPDATE products
                        SET title = ?, collection = ?, description = ?,
                            price = ?, unit = ?, available = ?,
                            image_path = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (
                            title.strip(),
                            collection,
                            description,
                            price,
                            unit.strip(),
                            int(available),
                            image_path,
                            timestamp_now(),
                            product["id"],
                        ),
                    )

                st.success("Product updated.")
                st.rerun()

            if st.button("Delete selected product", type="secondary"):
                with connect() as con:
                    con.execute(
                        "DELETE FROM products WHERE id = ?",
                        (product["id"],),
                    )

                st.success("Product deleted from the local catalogue.")
                st.rerun()

        else:
            st.info(
                "No products have been added yet. "
                "Use the form below to add the first product."
            )

        st.markdown("---")
        st.markdown("#### Add a product")

        with st.form("add_product", clear_on_submit=True):
            new_title = st.text_input("Product name")

            new_collection = st.selectbox(
                "Collection",
                [item[0] for item in COLLECTIONS],
            )

            new_description = st.text_area("Description")

            price_col, unit_col = st.columns(2)

            new_price = price_col.number_input(
                "Price (₹)",
                min_value=0.0,
                value=0.0,
                step=50.0,
            )

            new_unit = unit_col.text_input(
                "Price unit",
                value="each",
            )

            new_available = st.checkbox(
                "Available for customers",
                value=True,
            )

            add_product = st.form_submit_button(
                "Add product",
                type="primary",
            )

        new_image = st.file_uploader(
            "Product photograph",
            type=["png", "jpg", "jpeg", "webp"],
            key="new_photo",
        )

        if add_product:
            if not new_title.strip():
                st.error("Enter a product name before adding it.")
            else:
                image_path = ""

                if new_image is not None:
                    suffix = Path(new_image.name).suffix.lower() or ".png"
                    filename = f"{uuid.uuid4().hex}{suffix}"
                    destination = UPLOADS / filename
                    destination.write_bytes(new_image.getvalue())
                    image_path = f"data/product_images/{filename}"

                with connect() as con:
                    con.execute(
                        """
                        INSERT INTO products(
                            title, collection, description, price, unit,
                            image_path, available, updated_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            new_title.strip(),
                            new_collection,
                            new_description,
                            new_price,
                            new_unit.strip(),
                            image_path,
                            int(new_available),
                            timestamp_now(),
                        ),
                    )

                st.success("Product added to the local catalogue.")
                st.rerun()


    # -----------------------------------------------------------------
    # Collections tab
    # -----------------------------------------------------------------

    with tabs[1]:
        st.subheader("Collection management")

        with connect() as con:
            collection_rows = con.execute(
                "SELECT * FROM collections ORDER BY name"
            ).fetchall()

        for collection_row in collection_rows:
            with st.expander(collection_row["name"]):
                with st.form(f"collection_{collection_row['name']}"):
                    collection_description = st.text_area(
                        "Description",
                        value=collection_row["description"],
                        key=f"desc_{collection_row['name']}",
                    )

                    active = st.checkbox(
                        "Show this collection as active",
                        value=bool(collection_row["active"]),
                        key=f"active_{collection_row['name']}",
                    )

                    save_collection = st.form_submit_button(
                        "Save collection"
                    )

                if save_collection:
                    with connect() as con:
                        con.execute(
                            """
                            UPDATE collections
                            SET description = ?, active = ?
                            WHERE name = ?
                            """,
                            (
                                collection_description,
                                int(active),
                                collection_row["name"],
                            ),
                        )

                    st.success("Collection settings saved.")
                    st.rerun()

        st.caption(
            "The six approved collection names are retained. "
            "Collection removal is disabled to protect the catalogue structure."
        )


    # -----------------------------------------------------------------
    # Contact and WhatsApp tab
    # -----------------------------------------------------------------

    with tabs[2]:
        st.subheader("Contact and WhatsApp settings")

        with connect() as con:
            settings = {
                row["key"]: row["value"]
                for row in con.execute("SELECT * FROM settings").fetchall()
            }

        with st.form("contact_settings"):
            artist = st.text_input(
                "Artist / business name",
                value=settings.get("artist_name", "Mamta Tewari"),
            )

            phone = st.text_input(
                "Contact phone",
                value=settings.get("phone", ""),
            )

            whatsapp = st.text_input(
                "WhatsApp number (include country code)",
                value=settings.get("whatsapp", ""),
            )

            email = st.text_input(
                "Email address",
                value=settings.get("email", ""),
            )

            location = st.text_input(
                "Location",
                value=settings.get("location", ""),
            )

            message = st.text_area(
                "Pre-filled WhatsApp enquiry message",
                value=settings.get("enquiry_message", ""),
            )

            save_contact = st.form_submit_button(
                "Save contact settings",
                type="primary",
            )

        if save_contact:
            values = {
                "artist_name": artist,
                "phone": phone,
                "whatsapp": whatsapp,
                "email": email,
                "location": location,
                "enquiry_message": message,
            }

            with connect() as con:
                for key, value in values.items():
                    con.execute(
                        """
                        INSERT INTO settings(key, value)
                        VALUES (?, ?)
                        ON CONFLICT(key)
                        DO UPDATE SET value = excluded.value
                        """,
                        (key, value),
                    )

            st.success("Contact settings saved in the local database.")


    # -----------------------------------------------------------------
    # Data and backup tab
    # -----------------------------------------------------------------

    with tabs[3]:
        st.subheader("Local data and backup")

        st.warning(
            "This stage uses a local SQLite database and local image storage. "
            "These persist on this computer, but Streamlit Community Cloud "
            "does not guarantee persistence for local files. Do not deploy "
            "this build for live customer editing until an external persistent "
            "database and image store are connected."
        )

        if DB.exists():
            st.download_button(
                "Download catalogue database backup",
                data=DB.read_bytes(),
                file_name="aipan_catalogue_backup.db",
                mime="application/octet-stream",
            )

        st.write(f"Database location: `{DB}`")
        st.write(f"Product images folder: `{UPLOADS}`")
        st.caption(
            "Never include .streamlit/secrets.toml in a backup uploaded to GitHub."
        )


# ---------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------

st.divider()
st.caption(
    "Aipan of Kumaon · Handcrafted with devotion · "
    "Inspired by Kumaon's timeless traditions"
)
