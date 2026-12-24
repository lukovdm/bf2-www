#!/bin/bash

docker compose exec db /usr/bin/pg_dumpall -U bf2 | gzip -9 > backup.sql.gz
