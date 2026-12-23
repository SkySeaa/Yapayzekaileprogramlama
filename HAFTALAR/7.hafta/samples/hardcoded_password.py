API_SECRET_KEY = "prod-super-secret-key-987654321"
DB_ADMIN_PASSWORD = "AdminPassword!2026"


def connect_production_db():
    return {
        "user": "admin",
        "password": DB_ADMIN_PASSWORD,
        "token": API_SECRET_KEY,
    }
