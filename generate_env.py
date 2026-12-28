"""Создать локальные секреты без перезаписи существующего .env."""
from secrets import token_urlsafe
from market.config import ROOT


def generate():
    password = token_urlsafe(27)
    with (ROOT / ".env").open("x", encoding="utf-8") as file:
        file.write(f"""PG_PASSWORD={password}
READ_PASSWORD={token_urlsafe(27)}
MB_EMAIL=admin@market.local
MB_PASSWORD=Ma7!{token_urlsafe(27)}
MB_DB_PASS={token_urlsafe(27)}
DATABASE_URL=postgresql://market:{password}@127.0.0.1:55438/market
""")


if __name__ == "__main__":
    generate()
