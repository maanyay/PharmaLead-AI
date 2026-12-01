def check_duplicate(new_lead, existing_leads):

    for lead in existing_leads:

        if (
            new_lead["organization_name"].strip().lower()
            == lead["organization_name"].strip().lower()
            and
            new_lead["location"].strip().lower()
            == lead["location"].strip().lower()
        ):

            return True

    return False


# Sample data
existing_leads = [
    {
        "organization_name": "ABC Hospital",
        "location": "Bengaluru"
    },
    {
        "organization_name": "XYZ Clinic",
        "location": "Mysuru"
    }
]

new_lead = {
    "organization_name": "ABC Hospital",
    "location": "Bengaluru"
}

if check_duplicate(new_lead, existing_leads):

    print("Duplicate Lead Found")

else:

    print("New Lead")