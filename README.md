# Docker deployment
Copy `.env.example` to `.env` on both hosts and set the same database passwords and IPs. Enter the real Telegram token only on the app host. Use a public repository or configure Git authentication separately. Never commit `.env`.

Primary/bot host: `docker compose --profile app up -d --build`.
Replica host: `docker compose --profile replica up -d --build`.
Stop the old application containers first (do not delete their volumes). Do not run two bots using the same token. The project creates separate named volumes. To stop the bot: `docker compose --profile app stop bot`.
