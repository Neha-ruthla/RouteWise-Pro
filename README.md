# RouteWise Pro – Courier Operations & Route Optimization

## Included
- SQLite persistence for parcels, locations and weighted roads.
- Parcel creation/deletion and delivery status lifecycle.
- Editable location network using latitude/longitude.
- Interactive OpenStreetMap/Leaflet map with location pins and optimized route overlay.
- Courier GPS sharing using browser Geolocation API (foreground page, permission required).
- Simulated courier movement for offline/presentation demonstrations.
- Merge Sort, 0/1 Knapsack, Dijkstra and Nearest Neighbour.
- Fresh local performance benchmarks.
- Optional Google Routes API traffic-aware route endpoint.

## Windows / VS Code setup
1. Extract the ZIP and open `RouteWise_Pro_Tracking` in VS Code.
2. Terminal:
   `python -m venv venv`
   `venv\\Scripts\\activate`
   `pip install -r requirements.txt`
   `copy .env.example .env`
   `python app.py`
3. Visit `http://127.0.0.1:5000`.

Database is auto-created at `data/routewise.db`.

## Real GPS
Open the app on the courier's phone using a secure HTTPS URL (or localhost for local testing), click **Start real GPS sharing**, and allow location permission. The page must remain open; browser/device background restrictions can pause updates. This is not silent/background tracking. For a remote dispatcher, deploy behind HTTPS and add authentication/authorization before exposing it publicly.

## Real traffic
The `/api/traffic-route` endpoint uses Google Routes API with `TRAFFIC_AWARE`. To enable:
- Create a Google Cloud project.
- Enable Routes API and configure billing/restrictions.
- Put the API key in `.env` as `GOOGLE_MAPS_API_KEY=your_key`.
- Restart Flask.
The endpoint accepts JSON `origin` and `destination` objects, each with numeric `lat` and `lng`. The current dashboard local Dijkstra optimizer still uses manually entered weighted roads; connecting traffic API results into the optimization graph is a further integration step, not automatic in this release.

## Honest project scope
- Map base layer is OpenStreetMap; internet is needed for map tiles.
- Browser GPS is real device location only when permission is granted and the page is active.
- Demo GPS is simulated and must be described as simulated.
- Traffic-aware API endpoint is optional and requires the user's own Google API key and billing. It is not active without configuration.
- No user login, role-based access, production security, automatic courier dispatch, push notifications, or guaranteed background tracking.
- Nearest Neighbour is a greedy heuristic, not guaranteed globally optimal.
