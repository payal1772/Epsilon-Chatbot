"""Read-only rules that every query must pass."""
import sqlglot
from sqlglot import exp
from sqlglot.tokens import TokenType

WRITES = (exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Create, exp.Drop, exp.Alter,
          exp.TruncateTable, exp.Into, exp.Command, exp.Grant, exp.Revoke)
FORBIDDEN = set("INSERT UPDATE DELETE MERGE DROP ALTER CREATE TRUNCATE INTO EXEC EXECUTE GRANT REVOKE DENY "
                "BACKUP RESTORE KILL SHUTDOWN DBCC BULK OPENROWSET OPENQUERY OPENDATASOURCE".split())
QUOTED = {TokenType.STRING, TokenType.NATIONAL_STRING, TokenType.IDENTIFIER}


def assert_read_only(sql):
    """Raise ValueError unless `sql` is exactly one SELECT that changes nothing."""
    try:
        # Check the words first: the parser can mistake a second statement for a column alias.
        for token in sqlglot.tokenize(sql, read="tsql"):
            if token.token_type not in QUOTED and token.text.upper() in FORBIDDEN:
                raise ValueError(f"Blocked: {token.text.upper()} is not allowed.")
        statements = sqlglot.parse(sql, read="tsql")
    except sqlglot.errors.SqlglotError as error:
        raise ValueError("Blocked: the query could not be checked.") from error
    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        raise ValueError("Blocked: only a single SELECT is allowed.")
    for node in statements[0].walk():
        if isinstance(node, WRITES):
            raise ValueError("Blocked: the query would change something.")
