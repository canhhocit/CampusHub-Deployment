"""Restore a QA-only logical backup into a network-isolated temporary container."""
import json
import secrets
import os
import subprocess as sp
import time
from verify_backend_qa import temporary_container

source = "campushub-qa-postgres"
db = "campushub_qa"
def execute(container, *args, data=None):
    return sp.check_output(["docker","exec","-i",container,*args],input=data,timeout=120)

def sql(container, statement):
    return execute(container,"psql","-XAtq","-v","ON_ERROR_STOP=1","-U",db,"-d",db,
                   "-c",statement).decode().strip()

def summary(container):
    tables = sql(container, "select tablename from pg_tables where schemaname='public' order by 1").splitlines()
    assert all(t.replace('_','').isalnum() for t in tables)
    counts = sql(container, " union all ".join(f"select '{t}',count(*) from {t}" for t in tables))
    amounts = sql(container, """select 'wallet',sum(balance),sum(frozen_balance) from wallets;
      select type,sum(amount) from wallet_transactions group by type order by 1;
      select debit,credit,sum(amount) from finance_entries group by debit,credit order by 1,2;
      select status,count(*),sum(price_snapshot),sum(deposit_amount),sum(platform_fee) from orders group by status order by 1;
      select status,count(*),sum(amount) from payout_requests group by status order by 1;
      select count(*) from flyway_schema_history where success""")
    return dict(rows=counts.splitlines(), amounts=amounts.splitlines())

if __name__ == "__main__":
    assert sql(source,"select current_database()") == db
    with temporary_container("--network","none","--memory=512m","-e","POSTGRES_USER="+db,
                             "-e","POSTGRES_PASSWORD","postgres:16-alpine",
                             env=dict(os.environ,POSTGRES_PASSWORD=secrets.token_hex(24))) as target:
        for i in range(40):
            if sp.run(["docker","exec",target,"pg_isready","-U",db,"-h","127.0.0.1"],stdout=sp.DEVNULL).returncode == 0:
                break
            time.sleep(1)
        before = summary(source)
        start = time.monotonic()
        backup = execute(source,"pg_dump","-U",db,"-Fc",db)
        mid = time.monotonic()
        execute(target,"pg_restore","-U",db,"-d",db,"--exit-on-error","--single-transaction",data=backup)
        end = time.monotonic()
        after = summary(target)
        assert before == after, "Row counts or financial totals differ"
        print(json.dumps(dict(tables=len(before['rows']), bytes=len(backup), backup_s=round(mid-start,3),
                              restore_s=round(end-mid,3), match=True, **after)))
