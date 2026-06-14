#!/bin/sh
# wait-for-mysql.sh

host="$1"
shift
cmd="$@"

until nc -z -v -w30 ${host%:*} ${host#*:}; do
  echo "Waiting for mysql server at $host..."
  sleep 1
done

echo "MySQL is up - executing command"
exec $cmd
