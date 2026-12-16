<?php

declare(strict_types=1);

require __DIR__ . '/../src/ForecastProxy.php';

$failures = 0;
function check(bool $ok, string $name): void
{
    global $failures;
    if (!$ok) {
        $failures++;
        fwrite(STDERR, "FAIL: $name\n");
    }
}

$proxy = new ForecastProxy('http://api:5000/');
$legacy = '{"errorCode":"404","errorMessage":"The necessary fields are missing","fields":"address and degree needed"}';

[$status, $body] = $proxy->handle([]);
check($status === 404, 'missing fields: status 404');
check($body === $legacy, 'missing fields: legacy body');

[$status, $body] = $proxy->handle(['street' => 'a', 'city' => 'b', 'state' => 'CA']);
check($status === 404 && $body === $legacy, 'missing degree');

[$status, $body] = $proxy->handle(['street' => ['x'], 'city' => 'b', 'state' => 'CA', 'degree' => 'F']);
check($status === 404 && $body === $legacy, 'non-string field');

$url = $proxy->buildUpstreamUrl([
    'street' => 'a b&c', 'city' => 'LA', 'state' => 'CA', 'degree' => 'F', 'extra' => 'x',
]);
check(
    $url === 'http://api:5000/api/forecast?street=a+b%26c&city=LA&state=CA&degree=F',
    'url encoding, only 4 keys, trimmed base: ' . $url
);

exit($failures === 0 ? 0 : 1);
