"""Show any write permissions the database login has:  python -m scripts.check_access"""
from epsilon.fabric.client import run_query

WRITE = {"INSERT", "UPDATE", "DELETE", "ALTER", "CONTROL", "CREATE TABLE", "TAKE OWNERSHIP"}


def permissions(target, kind):
    rows = run_query("SELECT DISTINCT permission_name FROM sys.fn_my_permissions(?, ?)", (target, kind))
    return WRITE & {r["permission_name"] for r in rows}


def main():
    print("Database write permissions:", permissions(None, "DATABASE") or "none")
    for t in run_query("SELECT TABLE_SCHEMA, TABLE_NAME FROM INFORMATION_SCHEMA.TABLES"):
        name = f"[{t['TABLE_SCHEMA']}].[{t['TABLE_NAME']}]"
        writable = permissions(name, "OBJECT")
        if writable:
            print(name, writable)


if __name__ == "__main__":
    main()
