# Alembic migrations

Schema evolution for Strobedash's Postgres DB. **Alembic is the single source of
truth for schema** — `Base.metadata.create_all` is no longer called on startup.

## Daily workflow

### Creating a new migration

After you change `service/db/models.py`:

```bash
poetry run alembic revision --autogenerate -m "short description"
```

Then **always review the generated file** in `migrations/versions/` — autogenerate
is good, not perfect. It can miss:
- Column renames (emits drop + add — you probably want `op.alter_column(..., new_column_name=...)`)
- Server-side defaults that changed
- Data migrations (it never generates these — write them by hand)
- Enum value changes (needs manual SQL)

### Applying migrations

```bash
poetry run alembic upgrade head   # apply all pending
poetry run alembic current        # show current revision
poetry run alembic history        # list all revisions
```

### Rolling back (local only — do NOT do this on prod without thought)

```bash
poetry run alembic downgrade -1   # one step back
poetry run alembic downgrade base # all the way back
```

## Writing good migrations

- **One logical change per migration.** "Add brand segmentation columns" is one.
  "Add brand columns and reshape integrations table" is two.
- **Nullable columns on existing tables.** Adding `NOT NULL` without a default on
  a live table will crash on existing rows. Add as nullable, backfill, then tighten.
- **Never edit a migration once it's been applied anywhere.** Write a new one that
  fixes it forward.
- **Test the downgrade path** on local before committing. If `downgrade()` is empty
  because a change is irreversible, add a `raise NotImplementedError` with a comment
  explaining why — rather than a silently-broken no-op.

## Bootstrapping a fresh environment

```bash
createdb adgrow
poetry run alembic upgrade head
```

This runs all migrations from scratch, including the initial baseline that creates
every table.

## When DATABASE_URL points to prod

`migrations/env.py` reads `DATABASE_URL` from env via `service.config`. Make sure
you know which DB you're about to migrate against:

```bash
poetry run python -c "from service.config import get_settings; print(get_settings().database_url[:40])"
```

Prefer running prod migrations from the Railway shell (or release command) so
you're explicitly in the prod context, not your local shell.
