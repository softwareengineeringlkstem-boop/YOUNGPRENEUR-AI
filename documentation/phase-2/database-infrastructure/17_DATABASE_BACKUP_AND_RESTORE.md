# 17 Database Backup and Restore

Development PostgreSQL backup example:
```bash
pg_dump --format=custom --file=youngpreneur_ai_dev.backup "$DATABASE_URL"
```
Restore only to an explicitly selected disposable database:
```bash
pg_restore --clean --if-exists --dbname=youngpreneur_ai_dev_restore youngpreneur_ai_dev.backup
```

Protect dumps as sensitive data. Encrypt off-site backups, restrict access and test restoration. This phase has not created or restored a database backup; no restoration guarantee is claimed.