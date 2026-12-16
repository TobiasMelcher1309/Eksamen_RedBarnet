import subprocess
from pathlib import Path

command = [
    "docker",
    "compose",
    "exec",
    "-T",
    "db",
    "sh",
    "-c",
    "exec mysqldump --no-tablespaces --single-transaction "
    "--routines --triggers --events "
    '-u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"',
]

result = subprocess.run(command, capture_output=True)

if result.returncode != 0:
    print("Backup fejlede:")
    print(result.stderr.decode("utf-8", errors="replace"))
    raise SystemExit(result.returncode)

backup_file = Path("backup.sql")
backup_file.write_bytes(result.stdout)

if backup_file.stat().st_size == 0:
    print("Backupfilen er tom.")
    raise SystemExit(1)

print(f"Backup gennemført: {backup_file.stat().st_size:,} bytes")
