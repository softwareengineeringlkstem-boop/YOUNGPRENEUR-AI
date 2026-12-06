# 15 Database Configuration

Flask-SQLAlchemy and SQLAlchemy 2.x are initialized centrally. PostgreSQL is the required development and deployment database; SQLite is restricted to isolated automated tests.

Configure SQLAlchemy pooling, recycling and transaction/session patterns in later implementation. PostgreSQL SSL parameters belong in `DATABASE_URL` or deployment secret configuration, never in source.

The readiness endpoint performs `SELECT 1` for PostgreSQL. It has not been executed because no PostgreSQL connection exists.