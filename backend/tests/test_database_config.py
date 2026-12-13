from app.core.config import normalize_database_url


def test_neon_url_is_converted_to_asyncpg():
    url = normalize_database_url(
        "postgresql://owner:password@ep-example-pooler.neon.tech/neondb"
        "?sslmode=require&channel_binding=require"
    )

    assert url.startswith("postgresql+asyncpg://")
    assert "sslmode=" not in url
    assert "channel_binding=" not in url


def test_postgres_scheme_is_converted():
    url = normalize_database_url("postgres://owner:password@localhost:5432/database")
    assert url.startswith("postgresql+asyncpg://")


def test_empty_database_url_is_not_resolved():
    assert normalize_database_url("") == ""


def test_env_example_database_placeholder_is_not_resolved():
    placeholder = "postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require&channel_binding=require"
    assert normalize_database_url(placeholder) == ""
