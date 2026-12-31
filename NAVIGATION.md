# Navigation and current conditions

## Run locally

Follow the README setup for the Python environment and install frontend dependencies with `npm --prefix frontend ci`. Use `npm --prefix frontend run build` for an optimized bundle. If Windows denies the esbuild child process, `npm --prefix frontend run build:local` checks the same TypeScript and builds an unminified local preview using Vite and the TypeScript compiler.

Run `python -m backend --study data/studies/mumbai/study.json --port 18767` from the repository root. Open [the local preview](http://127.0.0.1:18767/).

## Directions and privacy

1. Select the network stage. Before disruption is the normal network. During disruption retains closures. After recovery uses the selected repair plan. Standalone scenarios have no repair stage.
2. In **Facilities**, choose a start, mode, services and time limit. Results rank by estimated journey time. The secondary distance is straight-line distance. Unreachable destinations remain identifiable with no time limit.
3. Choose a marker or **Route**. Select an alternative in Trip Explorer. Use **Start navigation** for a step preview. The actual entrance, road signs, bus boarding and accessibility require local checks.
4. In a supported secure browser, **My location** requests permission to show a GPS marker. **Use as start** shares a rounded point. **Follow GPS & reroute** sends the start and later off-route positions to the route server at five decimal places. The server excludes these trips from its result cache. External traffic requests use the fixed corridor bounds. No GPS point is sent to the traffic provider.
5. **Stop GPS** ends tracking. The selected start remains until replaced or reset. Switching away from guidance, arriving, leaving coverage or denying location also stops tracking. Coverage is limited to the Mumbai corridor. Use a pin when location is unavailable.

A fix needs accuracy within 35 m and age within 15 seconds. Position is projected onto route segments. Replanning needs at least three off-route readings spanning six seconds, with 30 seconds between automatic requests. The distance threshold is the greater of 48 m or twice the reported uncertainty. Two accurate fixes within 22 m end guidance. These thresholds are implementation choices, not field validation. Bus shapes, access paths and turns remain approximate. The 152-trip recovery analysis stays independent of GPS and live data.

## Service information

Emergency compares three documented services. Provider links, contacts and address notes appear on the cards. The Parel Hospital point is an address approximation at [96/97 Jerbai Wadia Road](https://www.parelhospital.com/contact.php), also listed for [Parel Institute of Orthopaedic Specialities](https://nearme.3o9.in/india-hospitals/Maharashtra/Mumbai/Parel%20Institute%20Of%20Orthopaedic%20Specialities). Verify the exact entrance and floor. The map cannot determine clinical suitability, admission or ambulance response time.

The [BMC portal](https://bmchealth.in/en/) and [Charity Commissioner directory](https://charity.maharashtra.gov.in/en-us/CharityHospitals-en-US?id=1) have separate coverage. The links open the providers' own pages. No general capacity or historical count is shown as a vacant bed.

## Optional data connections

Without credentials and a provider feed, estimates remain available offline. No example represents live availability.

- **Incidents** are opt-in through Layers or Trip Explorer. Set the server environment variable `TOMTOM_API_KEY` to an authorized [TomTom Incident Details](https://docs.tomtom.com/traffic-api/documentation/tomtom-maps/v1/traffic-incidents/incident-details) key. The backend queries the same corridor at most once per minute per worker when requested. Purple incident markers and lines are informational. A nearby incident cannot identify the exact affected road or direction reliably enough to change routing.
- **Speeds and beds** use an operator-supplied JSON file. Set `NIRBADH_OBSERVATIONS` to its absolute path outside public assets. The operator's trusted integration replaces it atomically with current provider records. The server exposes only checked records through `GET /conditions`. The client polls every minute while visible. No patient information or credentials belong in the file.
- **Speed records** use exact OSM way IDs in the vehicle layer. Values in km/h from 1 to 120 replace fixed speeds for those ways in both directions. Zero marks a full closure. Records expire after five minutes. Only Car and Fastest requests with `use_traffic` enabled use these observations. Missing roads retain their modelled speeds.
- **Bed records** use exact hospital place IDs from `/study`. An integer zero is a reported zero. Missing, malformed, future and expired reports are unknown. Aggregate bed counts expire after 15 minutes. They never establish suitability for a particular service or affect emergency ranking.

The example timestamps below are deliberately expired. Use Unix seconds for each observation.

```json
{
  "source": "Example provider",
  "beds": {"F_H_TATA": {"observed_at": 1, "value": 0}},
  "speeds": {"osm:way:1459553147": {"observed_at": 1, "value": 12}}
}
```

## Checks

Run `node scripts/check_navigation.mjs` on Node 22.18+ to test GPS logic. Run `python -m unittest backend.tests.test_conditions backend.tests.test_navigation` for routing and data validation. The separate `python -m scripts.gps_preview` test server at port 18768 substitutes synthetic positions only on that test page. Start at Dadar East, choose Car and Tata Memorial, and enable GPS guidance. Select Off route, check the new starting pin, then choose Tata Memorial to confirm arrival and watch cleanup. Denied tests the manual fallback. The standard app never loads the test provider.
