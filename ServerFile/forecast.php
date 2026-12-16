<?php
    // Legacy standalone forecast endpoint (restored). API keys come from the
    // environment: GOOGLE_GEOCODE_KEY, FORECAST_API_KEY, FORECAST_API_BASE.
    header("Access-Control-Allow-Origin:*");
    header("Content-Type: application/json");

    # Error handling in PHP
    function errorHandler($enum, $errorMsg, $eFile, $eSeverity){
        throw new ErrorException($errorMsg);
    }
    set_error_handler("errorHandler");

    error_reporting(E_ERROR | E_WARNING | E_PARSE);

    function fail(){
        http_response_code(404);
        echo json_encode(array(
            "errorCode"    => "404",
            "errorMessage" => "The necessary fields are missing",
            "fields"       => "address and degree needed"
        ));
    }

    try{
        $geocodeKey  = getenv("GOOGLE_GEOCODE_KEY") ?: "";
        $forecastKey = getenv("FORECAST_API_KEY") ?: "";
        $forecastBase = rtrim(getenv("FORECAST_API_BASE") ?: "https://api.pirateweather.net/forecast", "/");

        if(!isset($_GET["street"]) || !isset($_GET["city"]) || !isset($_GET["state"]) || !isset($_GET["degree"])
            || $geocodeKey === "" || $forecastKey === ""){
            fail();
        }
        else{
            $query = urlencode($_GET["street"] . "," . $_GET["city"] . "," . $_GET["state"]);
            $url   = "https://maps.google.com/maps/api/geocode/xml?address=" . $query . "&key=" . urlencode($geocodeKey);

            $response = simplexml_load_file($url);

            if($response !== false && $response->status == 'OK'){
                $geometry = $response->result[0]->geometry;
                $lat      = $geometry->location->lat;
                $lng      = $geometry->location->lng;
                $degree   = ($_GET["degree"] == "C") ? "si" : "us";

                $forecast_query = "units=" . $degree . "&exclude=flags";
                $forecast_url   = $forecastBase . "/" . urlencode($forecastKey) . "/" . $lat . "," . $lng . "?" . $forecast_query;

                $forecast_result = file_get_contents($forecast_url);
                if($forecast_result === false){
                    fail();
                }
                else{
                    echo $forecast_result;
                }
            }
            else{
                fail();
            }
        }
    }catch(Throwable $e){
        fail();
    }
