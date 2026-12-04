# HotCRP reference server: PHP 8.3 (php-fpm) + nginx in one container; the database is a separate MariaDB container.
FROM php:8.3-fpm-bookworm
RUN apt-get update \
 && apt-get install -y --no-install-recommends nginx mariadb-client libicu-dev git \
 && docker-php-ext-install intl mysqli \
 && rm -rf /var/lib/apt/lists/*
COPY --from=hotcrp . /srv/hotcrp
COPY nginx.conf /etc/nginx/sites-enabled/default
COPY options.php /srv/hotcrp/conf/options.php
COPY seed-options.php /srv/hotcrp/conf/seed-options.php
COPY seed.php /srv/hotcrp/conf/seed.php
COPY seed_users.php /srv/hotcrp/conf/seed_users.php
COPY php.ini /usr/local/etc/php/conf.d/hotcrp.ini
RUN mkdir -p /srv/hotcrp/filestore /srv/hotcrp/test/var \
 && chown -R www-data:www-data /srv/hotcrp/filestore /srv/hotcrp/test/var \
 && chmod 644 /srv/hotcrp/conf/*.php
WORKDIR /srv/hotcrp
EXPOSE 80
CMD ["sh", "-c", "php-fpm -D && exec nginx -g 'daemon off;'"]
