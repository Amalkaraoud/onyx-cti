# IP geolocation (optional)

ONYX does not ship a geolocation database. MaxMind's GeoLite2 licence does not let
this repository redistribute it, so each operator downloads their own copy.

1. Create a free GeoLite account at MaxMind and generate a licence key.
2. `export MAXMIND_ACCOUNT_ID=... MAXMIND_LICENSE_KEY=...`
3. `python scripts/download_geolite2.py`
4. `pip install -e "./api[geoip]"`, then `export ONYX_GEOIP_DB=geoip/GeoLite2-City.mmdb`
5. `GET /api/geo/{public-ip}`

Obligations when you use it (read the [agreement](https://www.maxmind.com/en/geolite2/eula)):
keep the attribution that the API returns, and replace your copy within 30 days of
a new release (run the script again).

The result is analyst context only. It does not identify who used an address and
does not enter the confidence score.

Not covered: the Docker images do not include the database or the `geoip` extra.
