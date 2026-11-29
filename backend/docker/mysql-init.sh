#!/bin/sh
# Lo ejecuta la imagen de MySQL al crear el volumen por primera vez (docker-entrypoint-initdb.d).
# El usuario de la app ya tiene todos los permisos sobre MYSQL_DATABASE; aquí se le da también
# la BD de tests que crea Django (test_<MYSQL_DATABASE>) para ejecutar la suite contra MySQL.
set -e
mysql -uroot -p"$MYSQL_ROOT_PASSWORD" <<SQL
GRANT ALL PRIVILEGES ON \`test_${MYSQL_DATABASE}\`.* TO '${MYSQL_USER}'@'%';
FLUSH PRIVILEGES;
SQL
