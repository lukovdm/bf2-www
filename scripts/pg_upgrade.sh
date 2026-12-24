#!/bin/bash

# For this script to work the currently running container must be 
# the old postgres version, and the new version must already be in the
# docker-compose.yaml

# Make sure to remove the old backup volume.
# Do this manually beforehand, we don't want to accidentally
# overwrite the old backup unintentionally
if docker volume inspect db_backup; then
	echo "Please remove the db_backup docker volume manually."
	echo "If you want, you can back up this backup by creating"
	echo "a new volume and copying the backup there."
	echo ""
	echo '`docker volume rm db_backup`'
	exit
fi

docker compose pull
docker compose down web

./backup.sh

docker volume create --name db_backup
docker compose down

# Backup data. This can be restored simply by resetting the postgres
# version to the old version, copying the data back, and running it.
docker container run --rm -it \
           -v bf2-www_database_volume:/from \
           -v db_backup:/to \
           ubuntu bash -c "cd /from ; cp -av . /to"

# Delete old data
docker container run --rm -it \
	-v bf2-www_database_volume:/data \
	ubuntu bash -c "cd /data ; rm -r *"

# Restart and reinit DB using specified ENV
docker compose up -d db

sleep 10

cat backup.sql.gz | gunzip | docker compose exec -T db psql -U bf2 bf2_db

docker compose up -d

docker compose logs -f

echo "REMEMBER TO REMOVE THE OLD DOCKER IMAGES!!!!!"
echo "`docker image ls`"
echo "`docker image rm {IMAGE_NAME}:{TAG}`"
echo "REMEMBER TO REMOVE THE OLD DOCKER IMAGES!!!!!"
echo ""
echo "CHECK THAT THE WEBSITE WORKS!!!!!"
echo "Go to bfrisbee2s.nl in your browser"
echo "CHECK THAT THE WEBSITE WORKS!!!!!"
