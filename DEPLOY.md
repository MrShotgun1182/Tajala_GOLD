# Tajala Gold deployment instructions for server-side Codex

When the user requests a production deployment, read this file from the exact revision you intend to deploy. Follow the steps on the production server and report the outcome.

## Current release: convert stored prices from rials to toman

Commit `9671def` on the `main` branch of `MrShotgun1182/Tajala_GOLD` introduced toman pricing. The conversion covers gold rates, historical order and transaction rates, and product and order fees. Weights, stock counts, and percentages keep their existing units.

### Identify the target and check migration history

1. Identify the live deployment directory, repository, running revision, Compose project and files, web and Celery services, and the PostgreSQL database Django actually uses. Confirm production service names on the host. If the target is ambiguous, ask the operator before making changes. Keep connection credentials and customer data out of the report.
2. Run `git fetch origin main` and record the full target SHA. Verify that it contains `9671def` and review the changes since the running revision. Stop if this guide does not cover the target changes. Preserve local settings, environment files, media, and production volumes.
3. Check the four migrations below in the target database. If all four are applied, skip the conversion and verify the deployed revision and service health. If any are pending, reconcile the units in each table against deployment history and backups. Resolve any uncertainty about manual conversions or writes by an older application before proceeding.

| Django migration | Table | Monetary columns |
| --- | --- | --- |
| `gold.0004_toman_amounts` | `gold_goldprice` | `price` |
| `orders.0003_toman_amounts` | `orders_ordermodel` | `gold_price_per_gram`, `other_costs` |
| `products.0005_toman_amounts` | `products_productmodel` | `other_costs` |
| `transactions.0002_toman_amounts` | `transactions_goldtransactionmodel` | `gold_price_per_gram` |

### Deploy and verify

1. Put only Tajala Gold into maintenance mode. Stop its scheduler, let active jobs finish, then stop its web processes and workers. Keep PostgreSQL and other sites available.
2. With writes paused, back up the verified database to a secure location using `pg_dump -Fc`. Check its exit status and confirm that `pg_restore --list` can read the archive. For each table, record the row count. For each listed column, record its current unit, exact sum, and several sample values keyed by primary key.
3. Stage the verified SHA using the site's existing release process. For a live Git checkout, use a fast-forward-only update. Build the required application images and verify the production settings and code path inside the execution container. The repository's default web startup command runs migrations automatically. Keep it stopped until the migration plan has been reviewed and applied.
4. Using the new code and production database connection, run `python manage.py check` followed by `python manage.py migrate --plan` in a one-off web container. For Compose, use `docker compose <production project and file options> run --rm --no-deps web python manage.py migrate --plan`, substituting the verified options and service name. If the plan contains only the expected pending migrations, run `python manage.py migrate --noinput` with the same configuration. Let Django perform the conversion. Do not execute the conversion SQL manually or use `--fake`.
5. Before reopening the site, run `python manage.py showmigrations gold orders products transactions` and confirm all four migrations are applied. Check that row counts match the baseline. For each newly converted column, verify that the new sum multiplied by ten equals the original sum exactly. Repeat the check for every recorded sample. For previously converted columns, compare sums and samples directly. Identify any empty tables in the report.
6. Start the site's web processes, workers, and scheduler on the verified revision. Check service health, the displayed currency unit, and an existing order or transaction using authorized access. If a valid gold rate is available, compare the displayed rate with the stored toman value. Restore traffic after verification and report the active SHA, maintenance status, migrations applied, and comparison results.

If a check or migration fails, keep writes paused. Report the failed step and which migrations Django recorded as applied. Resume from that recorded state. Coordinate any database restore with the application rollback so that rial-based code cannot write to toman-denominated data.
