def calculate_score(lead):

    score = 0
    reasons = []

    # 1. Organization type
    if lead["organization_type"] == "Hospital":
        score += 20
        reasons.append("Hospital organization")

    elif lead["organization_type"] == "Laboratory":
        score += 15
        reasons.append("Laboratory organization")

    elif lead["organization_type"] == "Clinic":
        score += 12
        reasons.append("Clinic organization")

    else:
        score += 10

    # 2. Product interest
    if lead["product_interest"] == "Oncology":
        score += 20
        reasons.append("Relevant product interest")

    else:
        score += 12

    # 3. Business potential
    if lead["business_potential"] == "High":
        score += 20
        reasons.append("High business potential")

    elif lead["business_potential"] == "Medium":
        score += 12

    else:
        score += 5

    # 4. Engagement level
    if lead["engagement_level"] == "High":
        score += 15
        reasons.append("High engagement")

    elif lead["engagement_level"] == "Medium":
        score += 10

    else:
        score += 5

    # 5. Purchase intent
    if lead["purchase_intent"] == "High":
        score += 15
        reasons.append("High purchase intent")

    elif lead["purchase_intent"] == "Medium":
        score += 10

    else:
        score += 5

    # 6. Geographic location
    if lead["location"] == "Bengaluru":
        score += 10
        reasons.append("Location matches target territory")

    else:
        score += 5

    return score, reasons


def classify_priority(score):

    if score >= 75:
        return "High"

    elif score >= 50:
        return "Medium"

    else:
        return "Low"


# Test the scoring system
if __name__ == "__main__":

    lead = {
        "organization_type": "Hospital",
        "product_interest": "Oncology",
        "business_potential": "High",
        "engagement_level": "High",
        "purchase_intent": "High",
        "location": "Bengaluru"
    }

    score, reasons = calculate_score(lead)

    priority = classify_priority(score)

    print("Lead Score:", score)
    print("Priority:", priority)
    print("Reasons:", reasons)