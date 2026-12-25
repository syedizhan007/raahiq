# Karachi live arrivals
The first screen uses app.py. More options opens advanced.py. The search follows the listed direction, using direct trips or one change. Static GTFS times are blank. The public tracker uses a third-party feed. No direct operator contract was verified. Neither schedules nor simulated positions are used.

## Reports
A rider can report a bus at the selected boarding stop. Reports are unverified. Only the newest observation at that stop or earlier on the same source variant appears for five minutes. Observations never generate countdowns. The screen polls every 20 seconds. Storage uses FARE_DATABASE_URL (PostgreSQL) or local pending.sqlite3. SQLite data may disappear on Cloud restarts. Reports contain only route key, stop sequence and server time. No identity or rider GPS is collected. This pilot has no independent verification or abuse protection.

## Operator configuration
Set BUS_FEED_URL in Streamlit secrets to a trusted HTTPS JSON endpoint. Optional BUS_FEED_TOKEN goes in the Authorization Bearer header. Keep both out of Git. The operator or adapter must supply a JSON array with one prediction per approaching vehicle and boarding stop.
- record_id matches Karachi/Karachi_RaahiQ.csv including source and direction.
- stop_seq is the target boarding sequence and last_seq is the last served sequence, both 1-based integers on that same record.
- timestamp is the vehicle observation time and arrival is predicted arrival at stop_seq. Use integer Unix seconds UTC.
- lat and lon are GPS numbers in decimal degrees.
The endpoint must map vehicle trips to the exact local sequence. This is a JSON contract, not direct GTFS-RT protobuf support. Refresh cache is 15 seconds. Predictions expire at 90 seconds of observation age, with a maximum two-hour horizon. Device clock is not used. Invalid or absent feeds leave the time unknown.

## Public tracker
https://raahiq-karachi-live.vercel.app/ is separately deployed from tracker/ on Vercel. Routes and stop IDs come from https://bus-kahan-hai.vercel.app/api/transit (Bus Kahan Hai, fetched 2026-12-25). The server requests a selected stop and direction, excludes retained routes and requires a matching live vehicle ID with recent lastSeenAt. That time records upstream detection, not an independently authenticated GPS sensor time. Only a matching near-route vehicle is returned. ETA interpolates between timetable offsets along the nearest ordered pair of stops within 350 m. Stops are not a full street geometry. Actual travel time can vary. Scheduled times are displayed separately. No fallback simulation. External uptime, coverage, reuse terms and live vehicle availability depend on the provider. Run node tracker/test.cjs for fixtures. Streamlit uses exact SMTA stop-name matches with manually mapped direction only.

When no live bus is approaching, the tracker displays up to three estimated stop times for today in Karachi. Each uses a published departure plus the stop arrival offset in seconds. These are unconfirmed timetable estimates. A stop can be linked directly with #R4-14013.

Journey links use #R4-14013~14033. A stop-only link fills the starting point. Search chooses direct rides first, otherwise one transfer by shared stop name. The selected leg determines the boarding stop and live data.

The opt-in phone fix is used in memory for straight-line nearest stop ranking. No GPS coordinates from the phone are sent to the tracker API. Map tiles are served by OpenStreetMap which sees the viewed area. Optional directions links open Google Maps for the boarding pin. Route pins can differ by road side. The boarding pin for the selected direction takes precedence over the generic nearest name. Ticket ranges use the historical PBS rates published by Dawn on 1 February 2025, https://www.dawn.com/news/1888967. Each boarding is counted separately. This is a budget estimate only. No fare is inferred from map distances.

To run the DOM tests install jsdom@26 and leaflet@1.9.4 in a temporary npm prefix, then run node geo.test.cjs from tracker/ with NODE_PATH pointing to that prefix's node_modules.

On location permission the numbered map shows the closest three distinct stop names. Select a pin to change the start. The closest platform by distance can be across the road, so check direction on the journey map. Run node tracker/check-feed.cjs with curl available for a live external check. It samples twice 40 seconds apart and looks for a plausible movement of at least 30 m on the same route, direction and vehicle key. It separately checks the public ETA for an upcoming stop. Nonzero status indicates insufficient evidence or a fetch failure. The deployment filters out unmatched vehicles and stale records. GPS-derived minutes round up after interpolation to whole seconds.
