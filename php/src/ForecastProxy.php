<?php

declare(strict_types=1);

/**
 * Thin proxy from the public forecast.php endpoint to the Python weather API.
 */
final class ForecastProxy
{
    private const FIELDS = ['street', 'city', 'state', 'degree'];

    private string $apiBaseUrl;
    private int $timeoutS;

    public function __construct(string $apiBaseUrl, int $timeoutS = 15)
    {
        $this->apiBaseUrl = $apiBaseUrl;
        $this->timeoutS = $timeoutS;
    }

    /**
     * @param array<string, mixed> $query usually $_GET
     * @return array{0: int, 1: string} [HTTP status, JSON body]
     */
    public function handle(array $query): array
    {
        foreach (self::FIELDS as $field) {
            if (!isset($query[$field]) || !is_string($query[$field])) {
                return [404, self::json([
                    'errorCode' => '404',
                    'errorMessage' => 'The necessary fields are missing',
                    'fields' => 'address and degree needed',
                ])];
            }
        }

        $ch = curl_init($this->buildUpstreamUrl($query));
        if ($ch === false) {
            return self::unavailable();
        }
        curl_setopt_array($ch, [
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_HTTPGET => true,
            CURLOPT_CONNECTTIMEOUT => $this->timeoutS,
            CURLOPT_TIMEOUT => $this->timeoutS,
            CURLOPT_FOLLOWLOCATION => false,
            CURLOPT_HTTPHEADER => ['Accept: application/json'],
        ]);
        $body = curl_exec($ch);
        $errno = curl_errno($ch);
        $status = (int) curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
        curl_close($ch);

        if ($errno !== 0 || !is_string($body) || $status < 100) {
            return self::unavailable();
        }
        return [$status, $body];
    }

    /**
     * @param array<string, mixed> $query
     */
    public function buildUpstreamUrl(array $query): string
    {
        $params = [];
        foreach (self::FIELDS as $field) {
            if (isset($query[$field]) && is_string($query[$field])) {
                $params[$field] = $query[$field];
            }
        }
        return rtrim($this->apiBaseUrl, '/') . '/api/forecast?' . http_build_query($params);
    }

    /**
     * @return array{0: int, 1: string}
     */
    private static function unavailable(): array
    {
        return [502, '{"errorCode":"502","errorMessage":"Weather service unavailable"}'];
    }

    /**
     * @param array<string, string> $data
     */
    private static function json(array $data): string
    {
        return json_encode($data, JSON_UNESCAPED_SLASHES | JSON_THROW_ON_ERROR);
    }
}
