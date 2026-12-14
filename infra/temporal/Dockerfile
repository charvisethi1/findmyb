# Temporal dev server (SQLite on a persistent disk). Runs as root so it can write to
# Render's mounted disk regardless of its ownership. See docs/DECISIONS.md D-005.
FROM temporalio/temporal:1.10.2
USER root
EXPOSE 7233 8233
ENTRYPOINT ["temporal", "server", "start-dev", "--ip", "0.0.0.0", "--db-filename", "/data/temporal.db", "--namespace", "default"]
