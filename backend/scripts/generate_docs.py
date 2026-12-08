# ruff: noqa: E501 -- Markdown metni üreten uzun dize sabitleri bilinçli olarak bölünmedi
"""API ve veritabanı şeması dokümanlarını KODDAN üretir (elle yazılan doküman koddan sapmasın diye).

Kullanım (backend klasöründe):  python -m scripts.generate_docs
Çıktı: docs/api.md, docs/openapi.json, docs/veritabani-semasi.md
Veritabanı bağlantısı gerekmez; şema SQLAlchemy modellerinden, API FastAPI'nin OpenAPI şemasından okunur.
"""

import json
from pathlib import Path

from sqlalchemy import CheckConstraint, Index, UniqueConstraint
from sqlalchemy.dialects import postgresql

from app.main import app
from app.models import Base

DOCS = Path(__file__).resolve().parents[2] / "docs"

ROLE_BY_PREFIX = [
    ("/api/v1/admin/", "Yönetici"),
    ("/api/v1/staff/", "Görevli"),
    ("/api/v1/listings", "Öğrenci"),
    ("/api/v1/reservations", "Öğrenci"),
    ("/api/v1/me/", "Öğrenci"),
    ("/api/v1/support/", "Öğrenci"),
]
PUBLIC = {
    "/api/v1/health",
    "/api/v1/health/db",
    "/api/v1/auth/login",
    "/api/v1/auth/logout",
    "/api/v1/auth/refresh",
    "/api/v1/auth/register",
    "/api/v1/auth/verify-email",
    "/api/v1/auth/password-reset/request",
    "/api/v1/auth/password-reset/confirm",
}
GROUPS = [
    ("Sağlık", "/api/v1/health"),
    ("Kimlik doğrulama", "/api/v1/auth"),
    ("Öğrenci – ilan ve rezervasyon", "/api/v1/listings"),
    ("Öğrenci – ilan ve rezervasyon", "/api/v1/reservations"),
    ("Öğrenci – ilan ve rezervasyon", "/api/v1/me"),
    ("Öğrenci – Askıda Öğün", "/api/v1/support"),
    ("Görevli", "/api/v1/staff"),
    ("Yönetici", "/api/v1/admin"),
]


def role(path: str) -> str:
    if path in PUBLIC:
        return "Herkes"
    if path == "/api/v1/auth/me":
        return "Giriş yapmış"
    return next((r for p, r in ROLE_BY_PREFIX if path.startswith(p)), "?")


def first_line(text: str | None) -> str:
    """Açıklamanın ilk paragrafı (çok satıra bölünmüş docstring tek satıra birleştirilir)."""
    para = (text or "").strip().split("\n\n")[0]
    return " ".join(x.strip() for x in para.split("\n")).replace("|", "\\|")


def params(op: dict) -> str:
    out = []
    for p in op.get("parameters", []):
        if p.get("in") == "query":
            out.append(f"`{p['name']}`" + ("" if p.get("required") else "?"))
    return ", ".join(out)


def body(op: dict, spec: dict) -> str:
    content = op.get("requestBody", {}).get("content", {})
    for ctype, c in content.items():
        ref = c.get("schema", {}).get("$ref", "")
        name = ref.split("/")[-1]
        if ctype.startswith("multipart"):
            return "dosya (multipart)"
        schema = spec["components"]["schemas"].get(name, {})
        props = list(schema.get("properties", {}))
        return "{" + ", ".join(props) + "}" if props else name
    return ""


def build_api() -> str:
    spec = app.openapi()
    (DOCS / "openapi.json").write_text(
        json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    lines = [
        "# API Dokümantasyonu",
        "",
        "> Bu dosya `backend/scripts/generate_docs.py` ile **koddan otomatik üretilir**; elle düzenlemeyin.",
        "> Makinece okunabilir tam şema: [`openapi.json`](openapi.json) (Postman/Swagger'a içe aktarılabilir).",
        "> Geliştirme modunda (`DEBUG=true`) etkileşimli belge: `http://127.0.0.1:8000/docs`.",
        "",
        "- **Taban yol:** `/api/v1` · **Biçim:** JSON · **Kimlik:** `Authorization: Bearer <access_token>`",
        "- **Refresh token:** httpOnly, SameSite=Strict cookie (`/api/v1/auth` yolunda).",
        '- **Hata biçimi:** `{"detail": "<Türkçe mesaj>", "code": "<makine kodu>"}`; doğrulama hatalarında ek '
        "`fields` listesi (gönderilen değer yansıtılmaz). 404/405/500 de aynı biçimdedir.",
        "- **Yetki:** Rol her istekte veritabanından okunur. Rolü uymayan istek `403 forbidden`, oturumsuz istek "
        "`401` alır (tüm uç noktalar için otomatik testle doğrulanır: `tests/test_s6_authorization_matrix.py`).",
        "- **Hız sınırı:** Bazı uç noktalar IP başına sınırlıdır; aşılırsa `429 rate_limited` + `Retry-After` "
        "(bkz. PROJECT_DOCUMENTATION §10.3).",
        "- **Sayfalama:** Listeler `limit` ve `offset` sorgu parametreleriyle sayfalanır.",
        "",
    ]
    paths = spec["paths"]
    total = 0
    seen = set()
    for title, prefix in GROUPS:
        rows = []
        for path in sorted(paths):
            if not path.startswith(prefix) or path in seen:
                continue
            seen.add(path)
            for method, op in paths[path].items():
                total += 1
                summary = first_line(op.get("description")) or op.get("summary", "")
                rows.append(
                    f"| `{method.upper()}` | `{path.removeprefix('/api/v1')}` | {role(path)} | "
                    f"{params(op)} | {body(op, spec)} | {summary} |"
                )
        if rows:
            if f"## {title}" not in lines:
                lines += [
                    f"## {title}",
                    "",
                    "| Yöntem | Yol | Rol | Sorgu | Gövde alanları | Açıklama |",
                    "|---|---|---|---|---|---|",
                ]
            lines += rows
            lines.append("")
    lines.insert(2, f"Toplam **{total}** uç nokta.\n")
    return "\n".join(lines).replace("\n\n## ", "\n\n## ").rstrip() + "\n"


def col_type(c) -> str:
    try:
        return str(c.type.compile(dialect=postgresql.dialect())).lower()
    except Exception:  # noqa: BLE001
        return type(c.type).__name__.lower()


def build_schema() -> str:
    lines = [
        "# Veritabanı Şeması",
        "",
        "> Bu dosya `backend/scripts/generate_docs.py` ile **SQLAlchemy modellerinden otomatik üretilir**; "
        "elle düzenlemeyin. Şemanın kaynağı Alembic migration'larıdır (`backend/alembic/versions`); "
        "modeller ile migration'ların uyumu `alembic check` ile doğrulanır.",
        "",
        "- PostgreSQL 16 · kimlikler UUID (audit_logs: BIGINT) · zaman damgaları `timestamptz` (UTC saklanır, "
        "TR saatiyle gösterilir)",
        "- Durum alanları VARCHAR + CHECK (PostgreSQL ENUM yerine; bkz. dokümantasyon Ek A19)",
        "",
        "## İlişki diyagramı",
        "",
        "```mermaid",
        "erDiagram",
    ]
    tables = sorted(Base.metadata.tables.values(), key=lambda t: t.name)
    for t in tables:
        for fk in sorted(t.foreign_keys, key=lambda f: f.parent.name):
            lines.append(f'    {fk.column.table.name} ||--o{{ {t.name} : "{fk.parent.name}"')
    lines += ["```", ""]
    lines.append(f"## Tablolar ({len(tables)})")
    lines.append("")
    for t in tables:
        lines += [f"### `{t.name}`", ""]
        if t.comment:
            lines += [t.comment, ""]
        lines += ["| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |", "|---|---|---|---|---|"]
        for c in t.columns:
            keys = []
            if c.primary_key:
                keys.append("PK")
            for fk in c.foreign_keys:
                keys.append(
                    f"FK → `{fk.column.table.name}.{fk.column.name}` ({fk.ondelete or 'NO ACTION'})"
                )
            default = ""
            if c.server_default is not None:
                default = str(getattr(c.server_default, "arg", c.server_default))
            lines.append(
                f"| `{c.name}` | {col_type(c)} | {'evet' if c.nullable else 'hayır'} | "
                f"{default.replace('|', '/')} | {'; '.join(keys)} |"
            )
        cons = []
        for con in sorted(t.constraints, key=lambda x: str(x.name)):
            if isinstance(con, UniqueConstraint):
                cons.append(f"- UNIQUE `{con.name}` ({', '.join(c.name for c in con.columns)})")
            elif isinstance(con, CheckConstraint):
                sql = str(con.sqltext).replace("\n", " ")
                cons.append(f"- CHECK `{con.name}`: `{sql}`")
        for ix in sorted(t.indexes, key=lambda x: str(x.name)):
            assert isinstance(ix, Index)
            where = ix.dialect_options["postgresql"].get("where")
            kind = "UNIQUE INDEX" if ix.unique else "INDEX"
            cols = ", ".join(c.name for c in ix.columns) or ", ".join(
                str(e) for e in ix.expressions
            )
            cons.append(
                f"- {kind} `{ix.name}` ({cols})"
                + (f" WHERE `{where}`" if where is not None else "")
            )
        if cons:
            lines += ["", "**Kısıtlar ve indeksler**", "", *cons]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    (DOCS / "api.md").write_text(build_api(), encoding="utf-8", newline="\n")
    (DOCS / "veritabani-semasi.md").write_text(build_schema(), encoding="utf-8", newline="\n")
    print("docs/api.md, docs/openapi.json, docs/veritabani-semasi.md üretildi")
