# PharmaLead AI - Member 4
# Intelligent Lead Assignment Engine

representatives = [
    {
        "name": "Ravi",
        "location": "Bengaluru",
        "specialization": "Oncology",
        "workload": 4,
        "capacity": 10,
        "available": True
    },
    {
        "name": "Priya",
        "location": "Mysuru",
        "specialization": "Cardiology",
        "workload": 3,
        "capacity": 10,
        "available": True
    },
    {
        "name": "Arun",
        "location": "Bengaluru",
        "specialization": "Oncology",
        "workload": 8,
        "capacity": 10,
        "available": True
    }
]


def assign_representative(lead, reps_list):
    suitable_reps = []

    for rep in reps_list:
        location_match = rep["location"].lower() == lead["location"].lower()
        specialization_match = rep["specialization"].lower() == lead["specialization"].lower()
        has_capacity = rep["workload"] < rep["capacity"]
        is_available = rep.get("available", True)

        if location_match and specialization_match and has_capacity and is_available:
            suitable_reps.append(rep)

    if not suitable_reps:
        return {
            "status": "Unassigned",
            "assigned_rep": None,
            "reason": f"No available {lead['specialization']} representative with open capacity in {lead['location']}."
        }

    # Pick representative with lowest active workload ratio
    selected_rep = min(suitable_reps, key=lambda r: r["workload"] / r["capacity"])
    previous_workload = selected_rep["workload"]
    selected_rep["workload"] += 1

    return {
        "status": "Assigned",
        "assigned_rep": selected_rep["name"],
        "territory": selected_rep["location"],
        "specialization": selected_rep["specialization"],
        "updated_workload": f"{selected_rep['workload']}/{selected_rep['capacity']}",
        "reason": (
            f"Assigned to {selected_rep['name']} based on {lead['location']} territory match, "
            f"{lead['specialization']} specialization, and lowest active workload "
            f"({previous_workload}/{selected_rep['capacity']} prior to assignment)."
        )
    }


if __name__ == "__main__":
    sample_lead = {
        "organization": "ABC Pharmaceuticals",
        "location": "Bengaluru",
        "specialization": "Oncology"
    }
    print(assign_representative(sample_lead, representatives))