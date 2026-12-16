<?php

declare(strict_types=1);

require __DIR__ . '/../src/ForecastProxy.php';

$base = getenv('WEATHER_API_URL') ?: 'http://api:5000';

[$status, $body] = (new ForecastProxy($base))->handle($_GET);

http_response_code($status);
header('Content-Type: application/json');
echo $body;
