"""Fetch the latest Strava activity and save the fields the site shows.

Runs in GitHub Actions, so the Strava keys stay in the repo's secrets and
never reach the public page. Writes latest-run.json for index.html to read.
"""
import json
import os
import sys
import urllib.parse
import urllib.request

OUT_FILE = "latest-run.json"


def post_form(url, data):
    body = urllib.parse.urlencode(data).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=body), timeout=30) as r:
        return json.load(r)


def get_json(url, token):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    try:
        client_id = os.environ["STRAVA_CLIENT_ID"]
        client_secret = os.environ["STRAVA_CLIENT_SECRET"]
        refresh_token = os.environ["STRAVA_REFRESH_TOKEN"]
    except KeyError as missing:
        sys.exit(f"Missing repository secret: {missing}")

    auth = post_form("https://www.strava.com/oauth/token", {
        "client_id": client_id,
        "client_secret": client_secret,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    })
    if "access_token" not in auth:
        sys.exit(f"Strava refused the token refresh: {auth.get('message', 'unknown error')}")
    if auth.get("refresh_token") and auth["refresh_token"] != refresh_token:
        print("::warning::Strava issued a new refresh token. Update the STRAVA_REFRESH_TOKEN secret.")

    activities = get_json("https://www.strava.com/api/v3/athlete/activities?per_page=1", auth["access_token"])
    if not activities:
        print("No activities found; leaving the saved run unchanged.")
        return

    a = activities[0]
    run = {
        "name": a.get("name"),
        "type": a.get("type"),
        "distance": a.get("distance"),
        "moving_time": a.get("moving_time"),
        "start_date": a.get("start_date"),
        "summary_polyline": (a.get("map") or {}).get("summary_polyline"),
    }
    with open(OUT_FILE, "w") as f:
        json.dump(run, f, indent=2)
        f.write("\n")
    print(f"Saved: {run['name']}")


if __name__ == "__main__":
    main()
