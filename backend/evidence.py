"""Reviewed desk evidence for the pinned Mumbai study. Never grants routing access."""

from collections import defaultdict

REVIEW_DATE = "2027-01-01"
BOOKLET = "https://tmc.gov.in/assets/PDF/TMH_Patient_Booklet_2026_Low%20Res.pdf#page=95"
PROVIDERS = {
    "F_H_TATA": {
        "source": BOOKLET, "publisher": "Tata Memorial patient booklet, sections 23–24",
        "hours": "Casualty is listed 24 hours on the ground floor of the Main Building.",
        "access": "Wheelchair assistance is listed at the HBB, MB and GJB gates from 07:00 to 19:00. The map uses one approximate point for this campus.",
    },
    "F_H_WADIA": {
        "source": "https://nwmh.wadiahospitals.org/contact-us/", "publisher": "Wadia Maternity Hospital",
        "access": "Published address on Acharya Donde Marg, Parel. Gate and operating hours unconfirmed.",
    },
    "F_H_TB": {
        "source": "https://portal.mcgm.gov.in/irj/go/km/docs/documents/HomePage%20Data/FAQ/SANKALAN%20FAQ%20-ENGLISH%20COPY-%20MCGM%20MUMBAI.pdf#page=256",
        "publisher": "Mumbai municipal FAQ, Group of TB Hospitals, Sewri",
        "hours": "The municipal FAQ lists TB outpatient hours of 09:00–16:00 Monday to Saturday. The schedule may have changed.",
        "access": "The address refers to the campus on Jerbai Wadia Road. The outpatient entrance is unconfirmed.",
    },
    "F_H_MGM": {
        "source": "https://esic.gov.in/attachments/tenderfile/b2c9e1e8d4676220e5e5ae69df94f9ec.pdf#page=1",
        "publisher": "Mahatma Gandhi Memorial Hospital, 2023 notice via ESIC",
        "access": "The notice identifies the campus on Dr S. S. Rao Road, Parel. Current access and hours are unconfirmed.",
    },
    "F_H_GLENEAGLES": {
        "source": "https://www.gleneagleshospitals.co.in/mumbai/speciality/critical-care",
        "publisher": "Gleneagles Parel", "hours": "The hospital lists a 24-hour emergency department.",
    },
    "hosp:osm:n:7045291440": {
        "source": "https://www.siddhivinayakhealthcare.co.in/our-services",
        "publisher": "Siddhivinayak Healthcare", "hours": "Emergency and accident care is listed 24 hours.",
    },
    "hosp:osm:n:7066371677": {
        "source": "https://www.parelhospital.com/contact.php",
        "publisher": "Parel Hospital", "hours": "Emergency services are listed 24 hours.",
    },
    "F_S_ORION": {
        "source": "https://www.ies.edu/orion/contact.html", "publisher": "IES Orion, Dadar East",
        "hours": "Administrative office visits are listed from 09:00 to 12:30 Monday to Friday. Classroom hours may differ.",
    },
    "F_S_DON_BOSCO": {
        "source": "https://donboscomatunga.com/public/contact-us", "publisher": "Don Bosco High School, Matunga",
        "hours": "The school lists a 09:10 start, with parent visits from 09:30 to 11:30 and 15:00 to 16:00. Thursday is a holiday.",
    },
}


def study_evidence(raw, places):
    """Audit graph attachments separately from provider claims about a physical gate."""
    by_node = defaultdict(list)
    services = {}
    for edge in raw["edges"]:
        if edge["kind"] == "walk":
            by_node[edge["start"]].append(edge)
        elif edge["kind"] == "board":
            services[edge["asset"]] = edge["minutes"]
    sites = {}
    for f in raw["facilities"]:
        connectors = [e for node in f["entrances"] for e in by_node[node]]
        paired = [e for e in connectors if any(
            rev["end"] == e["start"] and rev["asset"] == e["asset"] for rev in by_node[e["end"]]
        )]
        sites[f["id"]] = {
            "gates_verified": False, "routing_points": len(f["entrances"]),
            "paired_links": len(paired), "sources": sorted({e["source_ref"] for e in paired}),
            "connector_metres": [round(e["minutes"] * 80, 1) for e in paired],
        }
    return {
        "reviewed": REVIEW_DATE, "sites": sites,
        "providers": {key: info for key, info in PROVIDERS.items() if key in places},
        "wait_minutes": dict(sorted(services.items())),
        "closures": "Synthetic only. No verified current closure feed is used for recovery.",
        "geometry": "No GTFS shapes in the frozen feed. Lines between stops are estimates.",
        "operational": False,
    }
