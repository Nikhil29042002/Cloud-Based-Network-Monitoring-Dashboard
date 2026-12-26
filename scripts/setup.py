from pathlib import Path
import secrets

with Path(".env").open("x") as f:
    for key in ("JWT_SECRET", "POSTGRES_PASSWORD", "ADMIN_PASSWORD", "VIEWER_PASSWORD"):
        print(key + "=" + secrets.token_urlsafe(36), file=f)
    print(
        "POSTGRES_USER=pulse\nPOSTGRES_DB=pulse\nADMIN_EMAIL=admin@netpulse.example\nVIEWER_EMAIL=viewer@netpulse.example\nORIGIN=http://localhost:3000\nINTERVAL=5\nSEED=42\nRETENTION=7\nSECURE=false",
        file=f,
    )
