from Fabric_db import run_query

WRITE = {"INSERT", "UPDATE", "DELETE", "ALTER", "CONTROL", "CREATE TABLE", "TAKE OWNERSHIP"}


def permissions(target, kind):
    rows = run_query("SELECT DISTINCT permission_name FROM sys.fn_my_permissions(?, ?)", (target, kind))
    return WRITE & {r["permission_name"] for r in rows}


found = permissions(None, "DATABASE")
print("Database write permissions:", found or "none")

for t in run_query("SELECT TABLE_SCHEMA, TABLE_NAME FROM INFORMATION_SCHEMA.TABLES"):
    name = f"[{t['TABLE_SCHEMA']}].[{t['TABLE_NAME']}]"
    writable = permissions(name, "OBJECT")
    if writable:
        print(name, writable)