FROM php:8.3-apache
ENV APACHE_DOCUMENT_ROOT=/var/www/public
RUN sed -ri -e 's!/var/www/html!${APACHE_DOCUMENT_ROOT}!g' /etc/apache2/sites-available/*.conf \
 && sed -ri -e 's!/var/www/!${APACHE_DOCUMENT_ROOT}!g' /etc/apache2/apache2.conf /etc/apache2/conf-available/*.conf
# Build context is ./php; forecast.php requires __DIR__.'/../src/ForecastProxy.php'
COPY public /var/www/public
COPY src /var/www/src
EXPOSE 80
