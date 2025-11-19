import sqlite3
from pathlib import Path

DB = Path("data/emergency.db")
if not DB.exists():
    print("Файл БД не найден:", DB)
    raise SystemExit(1)

conn = sqlite3.connect(str(DB))
cur = conn.cursor()

# получим имеющиеся колонки таблицы users
cur.execute("PRAGMA table_info(users);")
cols = [row[1] for row in cur.fetchall()]
print("Существующие колонки users:", cols)

wanted = {
    "full_name": "ALTER TABLE users ADD COLUMN full_name TEXT",
    "position": "ALTER TABLE users ADD COLUMN position TEXT",
    "comment": "ALTER TABLE users ADD COLUMN comment TEXT",
    "identifier": "ALTER TABLE users ADD COLUMN identifier TEXT",
    "can_edit": "ALTER TABLE users ADD COLUMN can_edit INTEGER DEFAULT 0"
}

to_add = [name for name in wanted.keys() if name not in cols]

if not to_add:
    print("Ничего не нужно добавлять — все колонки уже присутствуют.")
else:
    print("Добавляем колонки:", to_add)
    for name in to_add:
        sql = wanted[name]
        try:
            print("Выполняю:", sql)
            cur.execute(sql)
            conn.commit()
            print("Добавлено:", name)
        except Exception as e:
            print("Ошибка при добавлении", name, ":", e)
    print("Готово. Ещё раз проверим таблицу:")
    cur.execute("PRAGMA table_info(users);")
    cols2 = [row[1] for row in cur.fetchall()]
    print("Колонки теперь:", cols2)

conn.close()
