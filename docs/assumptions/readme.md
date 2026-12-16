# Assumptions: README task

- README documents the planned layout: `weather_api/app.py`, `__main__.py`, gunicorn in the container, and the env names from the plan's Interfaces. Sibling tasks deliver those files; this doc does not verify them.
- `GEOCODE_API_BASE` default is described as the Google Geocoding endpoint, since the config default was not checked.
- `PORT` is documented as read by `python -m weather_api` (per the design).
- Key rotation is an owner action; the README only instructs it. No history rewrite.
