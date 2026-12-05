# Native Ansible deployment
Three managed Ubuntu hosts: bot/controller 192.168.56.16 (local connection as kostkinya), primary 192.168.56.13 and replica 192.168.56.14 (SSH as ansible). Before running, ensure SSH public-key access and passwordless sudo on the two remote nodes, local sudo for kostkinya, GitHub repository is readable, and port 5432 is free of unrelated services. Run Ansible as kostkinya, using -K to provide the local sudo password; do not run the entire playbook under sudo. The playbook stops named old application containers without deleting volumes, creates a dedicated PostgreSQL 18 `devops` cluster, initializes streaming replication, and downloads the bot from the `docker` branch of the public GitHub repository. The bot uses the Ubuntu psycopg2 package via a venv with system site packages. No containers are used for these three services.

Copy `.env.example` to `.env`; enter real values. Use passwords of 12 or more letters/digits/underscore/hyphen for this lab. Do not commit `.env`.

```
set -a
source .env
set +a
ansible -i inventory all -m ping
ansible -i inventory all -b -K -m command -a whoami
ansible-playbook -i inventory playbook_tg_bot.yml --syntax-check
ansible-playbook -i inventory playbook_tg_bot.yml -K
```

Stop bot before submission: `ansible -i inventory bot -b -K -m systemd_service -a 'name=devops-tg-bot state=stopped enabled=false'`. Existing unrelated PostgreSQL clusters and Docker volumes are not deleted. If TCP 5432 is held by an unrelated service, resolve that conflict without destroying data. If a failed first pg_basebackup leaves a partial directory, inspect it before removing or moving it. Never start the original worker2 simultaneously with the clone at the same IP.
