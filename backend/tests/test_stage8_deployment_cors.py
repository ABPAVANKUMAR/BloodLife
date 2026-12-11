from fastapi.testclient import TestClient

from app.main import app, create_tables, migrate_database_schema

create_tables()
migrate_database_schema()


def test_hosted_frontend_origins_are_allowed_but_unknown_origin_is_rejected():
    with TestClient(app) as client:
        production = client.options(
            "/api/auth/register",
            headers={
                "Origin": "https://blood-life-46dn.vercel.app",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,authorization",
            },
        )
        assert production.status_code == 200
        assert production.headers["access-control-allow-origin"] == "https://blood-life-46dn.vercel.app"

        preview = client.options(
            "/api/auth/register",
            headers={
                "Origin": "https://blood-life-46dn-git-preview.vercel.app",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,authorization",
            },
        )
        assert preview.status_code == 200
        assert preview.headers["access-control-allow-origin"] == "https://blood-life-46dn-git-preview.vercel.app"

        unknown = client.options(
            "/api/auth/register",
            headers={
                "Origin": "https://evil.example.invalid",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert unknown.status_code == 400
        assert "access-control-allow-origin" not in unknown.headers
