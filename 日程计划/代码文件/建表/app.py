import os
import sys
import unicodedata
from pathlib import Path

import psycopg

BASE_DIR = Path(__file__).resolve().parent


def load_env():
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def display_width(text):
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def pad(text, width):
    return text + " " * (width - display_width(text))


def show_table(headers, rows):
    widths = [display_width(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], display_width(str(cell)))

    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    print(line)
    print("|" + "|".join(" " + pad(h, widths[i]) + " " for i, h in enumerate(headers)) + "|")
    print(line)
    for row in rows:
        print("|" + "|".join(" " + pad(str(c), widths[i]) + " " for i, c in enumerate(row)) + "|")
    print(line)


def main():
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    load_env()

    try:
        with psycopg.connect(dbname=os.getenv("PGDATABASE", "book_demo")) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT current_database(), current_user, version()")
                db, user, version = cur.fetchone()
                print(f"已连接：数据库={db}  用户={user}")
                print(f"版本：{version.split(',')[0]}\n")

                cur.execute(
                    """
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'library'
                    ORDER BY table_name
                    """
                )
                tables = [r[0] for r in cur.fetchall()]
                print("library 模式下的表：", ", ".join(tables), "\n")

                cur.execute(
                    """
                    SELECT b.title,
                           r.name,
                           br.borrow_date,
                           COALESCE(br.return_date::text, '未归还')
                    FROM library.borrow_records br
                    JOIN library.books   b ON b.book_id   = br.book_id
                    JOIN library.readers r ON r.reader_id = br.reader_id
                    ORDER BY br.record_id
                    """
                )
                rows = cur.fetchall()
                print("借阅记录：")
                show_table(["书名", "读者", "借出日期", "归还日期"], rows)

                cur.execute(
                    """
                    SELECT b.title, COUNT(br.record_id)
                    FROM library.books b
                    LEFT JOIN library.borrow_records br ON br.book_id = b.book_id
                    GROUP BY b.book_id, b.title
                    ORDER BY COUNT(br.record_id) DESC, b.book_id
                    """
                )
                rows = cur.fetchall()
                print("\n每本书借阅次数：")
                show_table(["书名", "借阅次数"], rows)
    except Exception as exc:
        print("连接或查询失败：", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
