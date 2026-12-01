from assignment import assign_representative
import lead_scoring
import duplicate_detection
import prediction

from flask import Flask, request, render_template, jsonify, redirect, url_for
import sqlite3
import re
from datetime import datetime

app = Flask(__name__)


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():
    conn = sqlite3.connect("pharmalead.db")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ==========================================
# UPDATE DATABASE TABLES
# ==========================================

def update_representatives_table():
    conn = get_connection()

    try:
        columns = [
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(representatives)"
            ).fetchall()
        ]

        if not columns:
            return

        if "location" not in columns:
            conn.execute(
                "ALTER TABLE representatives ADD COLUMN location TEXT"
            )

        if "specialization" not in columns:
            conn.execute(
                "ALTER TABLE representatives ADD COLUMN specialization TEXT"
            )

        if "availability" not in columns:
            conn.execute("""
                ALTER TABLE representatives
                ADD COLUMN availability TEXT DEFAULT 'Available'
            """)

        conn.commit()

    finally:
        conn.close()


# ==========================================
# HOME PAGE
# ==========================================

@app.route('/')
def home():
    return render_template('add_lead.html')


# ==========================================
# DASHBOARD
# ==========================================

@app.route('/dashboard')
def dashboard():
    conn = get_connection()

    try:
        total = conn.execute(
            "SELECT COUNT(*) FROM leads"
        ).fetchone()[0]

        high = conn.execute(
            "SELECT COUNT(*) FROM leads WHERE priority='High'"
        ).fetchone()[0]

        medium = conn.execute(
            "SELECT COUNT(*) FROM leads WHERE priority='Medium'"
        ).fetchone()[0]

        low = conn.execute(
            "SELECT COUNT(*) FROM leads WHERE priority='Low'"
        ).fetchone()[0]

        assigned = conn.execute(
            "SELECT COUNT(DISTINCT lead_id) FROM assignments"
        ).fetchone()[0]

        pending = total - assigned

    finally:
        conn.close()

    return render_template(
        'dashboard.html',
        total=total,
        high=high,
        medium=medium,
        low=low,
        assigned=assigned,
        pending=pending
    )


# ==========================================
# AI TEST ROUTES
# ==========================================

@app.route('/test_scoring')
def test_scoring():
    lead = {
        "organization_type": "Hospital",
        "product_interest": "Oncology",
        "business_potential": "High",
        "engagement_level": "High",
        "purchase_intent": "High",
        "location": "Bengaluru"
    }

    score, reasons = lead_scoring.calculate_score(lead)
    priority = lead_scoring.classify_priority(score)

    return jsonify({
        "score": score,
        "priority": priority,
        "reasons": reasons
    })


@app.route('/test_duplicate')
def test_duplicate():
    existing_leads = [
        {"organization_name": "ABC Hospital", "location": "Bengaluru"},
        {"organization_name": "XYZ Clinic", "location": "Mysuru"}
    ]

    new_lead = {
        "organization_name": "ABC Hospital",
        "location": "Bengaluru"
    }

    result = duplicate_detection.check_duplicate(
        new_lead, existing_leads
    )

    return jsonify({
        "duplicate": result,
        "message": "Duplicate potential customer found"
        if result else "New potential customer"
    })


@app.route('/test_prediction')
def test_prediction():
    result = prediction.predict_conversion(90, 3, 3)

    return jsonify({
        "conversion_prediction": result
    })


# ==========================================
# REGISTER NEW LEAD
# ==========================================

@app.route('/add_lead', methods=['POST'])
def add_lead():
    organization = request.form.get('organization', '').strip()
    organization_type = request.form.get('organization_type', '').strip()
    location = request.form.get('location', '').strip()
    product_interest = request.form.get('product_interest', '').strip()
    contact_person = request.form.get('contact_person', '').strip()
    email = request.form.get('email', '').strip().lower()
    purchase_intent = request.form.get('purchase_intent', '').strip()
    business_potential = request.form.get('business_potential', '').strip()
    engagement_level = request.form.get('engagement_level', '').strip()

    if not all([
        organization, organization_type, location,
        product_interest, contact_person, email,
        purchase_intent, business_potential, engagement_level
    ]):
        return "Error: All fields are required!"

    if not re.match(
        r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$',
        email
    ):
        return "Error: Invalid email address!"

    conn = get_connection()

    try:
        existing_email = conn.execute(
            "SELECT id FROM leads WHERE LOWER(email) = ?",
            (email,)
        ).fetchone()

        if existing_email:
            return "Duplicate lead! This email is already registered."

        existing_rows = conn.execute(
            "SELECT organization, location FROM leads"
        ).fetchall()

        existing_leads = [
            {
                "organization_name": row["organization"],
                "location": row["location"]
            }
            for row in existing_rows
        ]

        new_lead = {
            "organization_name": organization,
            "location": location
        }

        if duplicate_detection.check_duplicate(
            new_lead, existing_leads
        ):
            return "Duplicate organization and location found!"

        lead_data = {
            "organization_type": organization_type,
            "product_interest": product_interest,
            "business_potential": business_potential,
            "engagement_level": engagement_level,
            "purchase_intent": purchase_intent,
            "location": location
        }

        score, reasons = lead_scoring.calculate_score(lead_data)
        priority = lead_scoring.classify_priority(score)

        conn.execute("""
            INSERT INTO leads (
                organization, organization_type, location,
                product_interest, contact_person, email,
                purchase_intent, business_potential,
                engagement_level, score, priority
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            organization, organization_type, location,
            product_interest, contact_person, email,
            purchase_intent, business_potential,
            engagement_level, score, priority
        ))

        conn.commit()

        return (
            f"Lead registered successfully! "
            f"AI Score: {score}/100. "
            f"Priority: {priority}. "
            f"Reasons: {', '.join(reasons)}"
        )

    finally:
        conn.close()


# ==========================================
# VIEW LEADS
# ==========================================

@app.route('/leads')
def view_leads():
    conn = get_connection()

    try:
        rows = conn.execute(
            "SELECT * FROM leads"
        ).fetchall()

        leads_with_prediction = []

        engagement_map = {
            "High": 3,
            "Medium": 2,
            "Low": 1
        }

        intent_map = {
            "High": 3,
            "Medium": 2,
            "Low": 1
        }

        for row in rows:
            lead = dict(row)

            engagement = engagement_map.get(
                lead.get("engagement_level") or "Medium", 2
            )

            purchase_intent = intent_map.get(
                lead.get("purchase_intent") or "Medium", 2
            )

            result = prediction.predict_conversion(
                lead.get("score") or 0,
                engagement,
                purchase_intent
            )

            lead["conversion_prediction"] = result
            leads_with_prediction.append(lead)

    finally:
        conn.close()

    return render_template(
        'leads.html',
        leads=leads_with_prediction
    )


# ==========================================
# VIEW REPRESENTATIVES
# ==========================================

@app.route('/representatives')
def view_representatives():
    conn = get_connection()

    try:
        representatives = conn.execute(
            "SELECT * FROM representatives"
        ).fetchall()

    finally:
        conn.close()

    return render_template(
        'representatives.html',
        representatives=representatives
    )


# ==========================================
# ADD REPRESENTATIVE
# ==========================================

@app.route('/add_representative', methods=['POST'])
def add_representative():
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip().lower()
    location = request.form.get('location', '').strip()
    specialization = request.form.get('specialization', '').strip()

    if not all([name, email, location, specialization]):
        return "Error: All representative fields are required!"

    if not re.match(
        r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$',
        email
    ):
        return "Error: Invalid representative email address!"

    conn = get_connection()

    try:
        existing = conn.execute(
            "SELECT id FROM representatives WHERE LOWER(email) = ?",
            (email,)
        ).fetchone()

        if existing:
            return "This representative email is already registered!"

        columns = [
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(representatives)"
            ).fetchall()
        ]

        data = {
            "name": name,
            "email": email
        }

        if "location" in columns:
            data["location"] = location

        if "region" in columns:
            data["region"] = location

        if "specialization" in columns:
            data["specialization"] = specialization

        if "availability" in columns:
            data["availability"] = "Available"

        fields = list(data.keys())
        placeholders = ", ".join(["?"] * len(fields))

        conn.execute(
            f"INSERT INTO representatives "
            f"({', '.join(fields)}) "
            f"VALUES ({placeholders})",
            list(data.values())
        )

        conn.commit()

    finally:
        conn.close()

    return redirect(url_for('view_representatives'))


# ==========================================
# UPDATE REPRESENTATIVE DETAILS
# ==========================================

@app.route('/update_representative', methods=['POST'])
def update_representative():

    data = request.get_json(silent=True) or request.form

    representative_id = data.get('representative_id')
    specialization = data.get('specialization')
    location = data.get('location')

    if not representative_id:
        return jsonify({
            "error": "Representative ID is required"
        }), 400

    if not specialization or not location:
        return jsonify({
            "error": "Specialization and location are required"
        }), 400

    conn = get_connection()

    try:
        result = conn.execute("""
            UPDATE representatives
            SET specialization = ?, location = ?
            WHERE id = ?
        """, (
            specialization.strip(),
            location.strip(),
            representative_id
        ))

        if result.rowcount == 0:
            return jsonify({
                "error": "Representative not found"
            }), 404

        conn.commit()

        return jsonify({
            "message": "Representative details updated successfully",
            "representative_id": representative_id,
            "specialization": specialization.strip(),
            "location": location.strip()
        })

    finally:
        conn.close()


# ==========================================
# UPDATE REPRESENTATIVE AVAILABILITY
# ==========================================

@app.route(
    '/update_representative_availability',
    methods=['POST']
)
def update_representative_availability():

    data = request.get_json(silent=True) or request.form

    representative_id = data.get('representative_id')
    availability = data.get('availability', '').strip()

    if not representative_id:
        return jsonify({
            "error": "Representative ID is required"
        }), 400

    if availability not in ["Available", "On Leave"]:
        return jsonify({
            "error": "Availability must be Available or On Leave"
        }), 400

    conn = get_connection()

    try:
        result = conn.execute("""
            UPDATE representatives
            SET availability = ?
            WHERE id = ?
        """, (availability, representative_id))

        if result.rowcount == 0:
            return jsonify({
                "error": "Representative not found"
            }), 404

        conn.commit()

        return jsonify({
            "message": "Representative availability updated",
            "representative_id": representative_id,
            "availability": availability
        })

    finally:
        conn.close()


# ==========================================
# ASSIGNMENT PAGE
# ==========================================

@app.route('/assign')
def assign_page():
    conn = get_connection()

    try:
        leads = conn.execute(
            "SELECT id, organization FROM leads ORDER BY id DESC"
        ).fetchall()

        representatives = conn.execute("""
            SELECT id, name
            FROM representatives
            WHERE availability = 'Available'
            ORDER BY name
        """).fetchall()

    finally:
        conn.close()

    return render_template(
        'assign_lead.html',
        leads=leads,
        representatives=representatives
    )


# ==========================================
# MANUAL ASSIGNMENT
# ==========================================

@app.route('/assign_lead', methods=['POST'])
def assign_lead():
    lead_id = request.form.get('lead_id')
    representative_id = request.form.get('representative_id')

    if not lead_id or not representative_id:
        return "Error: Please select both a lead and a representative!"

    conn = get_connection()

    try:
        lead = conn.execute(
            "SELECT id FROM leads WHERE id = ?",
            (lead_id,)
        ).fetchone()

        rep = conn.execute("""
            SELECT id
            FROM representatives
            WHERE id = ? AND availability = 'Available'
        """, (representative_id,)).fetchone()

        if not lead or not rep:
            return "Error: Invalid lead or unavailable representative!"

        already_assigned = conn.execute(
            "SELECT id FROM assignments WHERE lead_id = ?",
            (lead_id,)
        ).fetchone()

        if already_assigned:
            return "Error: This lead is already assigned!"

        conn.execute("""
            INSERT INTO assignments
            (lead_id, representative_id, assigned_date, status)
            VALUES (?, ?, ?, ?)
        """, (
            lead_id,
            representative_id,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "Assigned"
        ))

        conn.commit()

    finally:
        conn.close()

    return redirect(url_for('view_assignments'))


# ==========================================
# INTELLIGENT ASSIGNMENT HELPER
# ==========================================

def intelligently_assign_one_lead(conn, lead):

    # Get only representatives who are available
    rows = conn.execute("""
        SELECT
            r.id,
            r.name,
            r.location,
            r.specialization,
            (
                SELECT COUNT(*)
                FROM assignments a
                WHERE a.representative_id = r.id
            ) AS workload
        FROM representatives r
        WHERE r.availability = 'Available'
    """).fetchall()

    reps_list = []

    for row in rows:
        reps_list.append({
            "id": row["id"],
            "name": row["name"],
            "location": row["location"] or "",
            "specialization": row["specialization"] or "",
            "workload": row["workload"],
            "capacity": 10,
            "available": True
        })

    if not reps_list:
        return {
            "status": "Unassigned",
            "reason": "No available representatives"
        }

    lead_data = {
        "organization": lead["organization"],
        "location": lead["location"],
        "specialization": lead["product_interest"]
    }

    result = assign_representative(
        lead_data,
        reps_list
    )

    if result.get("status") == "Unassigned":
        return result

    selected_rep = next(
        (
            rep for rep in reps_list
            if rep["name"] == result.get("assigned_rep")
        ),
        None
    )

    if selected_rep is None:
        return {
            "status": "Unassigned",
            "reason": "Assignment algorithm returned an unknown representative"
        }

    conn.execute("""
        INSERT INTO assignments
        (lead_id, representative_id, assigned_date, status)
        VALUES (?, ?, ?, ?)
    """, (
        lead["id"],
        selected_rep["id"],
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Assigned"
    ))

    return {
        "status": "Assigned",
        "organization": lead["organization"],
        "assigned_rep": selected_rep["name"],
        "territory": result.get("territory", ""),
        "specialization": result.get("specialization", ""),
        "updated_workload": result.get("updated_workload"),
        "reason": result.get("reason", "")
    }


# ==========================================
# INTELLIGENT ASSIGNMENT FOR ONE LEAD
# ==========================================

@app.route('/auto_assign_lead', methods=['POST'])
def auto_assign_lead():

    data = request.get_json(silent=True) or request.form
    lead_id = data.get('lead_id')

    if not lead_id:
        return jsonify({
            "error": "Please provide a lead ID!"
        }), 400

    conn = get_connection()

    try:
        lead = conn.execute("""
            SELECT id, organization, location,
                   product_interest, priority
            FROM leads
            WHERE id = ?
        """, (lead_id,)).fetchone()

        if not lead:
            return jsonify({
                "error": "Lead not found!"
            }), 404

        already_assigned = conn.execute("""
            SELECT id FROM assignments
            WHERE lead_id = ?
        """, (lead_id,)).fetchone()

        if already_assigned:
            return jsonify({
                "error": "This lead has already been assigned!"
            }), 409

        result = intelligently_assign_one_lead(conn, lead)

        if result["status"] == "Unassigned":
            return jsonify(result), 200

        conn.commit()

        return jsonify({
            "message": "Intelligent assignment successful!",
            **result
        })

    except Exception as e:
        conn.rollback()

        return jsonify({
            "error": str(e)
        }), 500

    finally:
        conn.close()


# ==========================================
# AUTOMATICALLY ASSIGN ALL HIGH-PRIORITY LEADS
# ==========================================

@app.route('/auto_assign_high_priority', methods=['POST'])
def auto_assign_high_priority():

    conn = get_connection()

    assigned_results = []
    unassigned_results = []

    try:
        # Select only unassigned high-priority leads
        leads = conn.execute("""
            SELECT l.id, l.organization, l.location,
                   l.product_interest, l.priority
            FROM leads l
            WHERE l.priority = 'High'
            AND NOT EXISTS (
                SELECT 1
                FROM assignments a
                WHERE a.lead_id = l.id
            )
            ORDER BY l.score DESC, l.id ASC
        """).fetchall()

        if not leads:
            return jsonify({
                "message": "No unassigned high-priority leads found.",
                "assigned_count": 0,
                "unassigned_count": 0,
                "results": []
            })

        for lead in leads:

            result = intelligently_assign_one_lead(conn, lead)

            if result["status"] == "Assigned":
                assigned_results.append({
                    "lead_id": lead["id"],
                    **result
                })

            else:
                unassigned_results.append({
                    "lead_id": lead["id"],
                    "organization": lead["organization"],
                    "reason": result.get(
                        "reason",
                        "No suitable representative"
                    )
                })

        conn.commit()

        return jsonify({
            "message": "High-priority assignment process completed.",
            "assigned_count": len(assigned_results),
            "unassigned_count": len(unassigned_results),
            "assigned_leads": assigned_results,
            "unassigned_leads": unassigned_results
        })

    except Exception as e:
        conn.rollback()

        return jsonify({
            "error": str(e)
        }), 500

    finally:
        conn.close()


# ==========================================
# VIEW ASSIGNMENTS
# ==========================================

@app.route('/assignments')
def view_assignments():
    conn = get_connection()

    try:
        assignments = conn.execute("""
            SELECT assignments.id,
                   leads.organization,
                   representatives.name AS representative_name,
                   assignments.assigned_date,
                   assignments.status
            FROM assignments
            JOIN leads
                ON assignments.lead_id = leads.id
            JOIN representatives
                ON assignments.representative_id = representatives.id
            ORDER BY assignments.id DESC
        """).fetchall()

    finally:
        conn.close()

    return render_template(
        'assignments.html',
        assignments=assignments
    )


# ==========================================
# API: GET ALL LEADS
# ==========================================

@app.route('/api/leads', methods=['GET'])
def api_get_leads():
    conn = get_connection()

    try:
        leads = conn.execute(
            "SELECT * FROM leads"
        ).fetchall()

        return jsonify([dict(lead) for lead in leads])

    finally:
        conn.close()


# ==========================================
# API: ADD LEAD
# ==========================================

@app.route('/api/leads', methods=['POST'])
def api_add_lead():

    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "error": "JSON data is required"
        }), 400

    fields = [
        'organization', 'organization_type', 'location',
        'product_interest', 'contact_person', 'email',
        'purchase_intent', 'business_potential',
        'engagement_level'
    ]

    values = [
        str(data.get(field, '')).strip()
        for field in fields
    ]

    if not all(values):
        return jsonify({
            "error": "All fields are required"
        }), 400

    email = values[5].lower()

    if not re.match(
        r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$',
        email
    ):
        return jsonify({
            "error": "Invalid email address"
        }), 400

    conn = get_connection()

    try:
        existing_email = conn.execute(
            "SELECT id FROM leads WHERE LOWER(email) = ?",
            (email,)
        ).fetchone()

        if existing_email:
            return jsonify({
                "error": "Duplicate email"
            }), 409

        existing_rows = conn.execute(
            "SELECT organization, location FROM leads"
        ).fetchall()

        existing_leads = [
            {
                "organization_name": row["organization"],
                "location": row["location"]
            }
            for row in existing_rows
        ]

        new_lead = {
            "organization_name": values[0],
            "location": values[2]
        }

        if duplicate_detection.check_duplicate(
            new_lead, existing_leads
        ):
            return jsonify({
                "error": "Duplicate organization and location"
            }), 409

        lead_data = {
            "organization_type": values[1],
            "product_interest": values[3],
            "business_potential": values[7],
            "engagement_level": values[8],
            "purchase_intent": values[6],
            "location": values[2]
        }

        score, reasons = lead_scoring.calculate_score(lead_data)
        priority = lead_scoring.classify_priority(score)

        conn.execute("""
            INSERT INTO leads (
                organization, organization_type, location,
                product_interest, contact_person, email,
                purchase_intent, business_potential,
                engagement_level, score, priority
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            values[0], values[1], values[2],
            values[3], values[4], email,
            values[6], values[7], values[8],
            score, priority
        ))

        conn.commit()

        return jsonify({
            "message": "Lead added successfully",
            "score": score,
            "priority": priority,
            "reasons": reasons
        }), 201

    finally:
        conn.close()


# ==========================================
# API: GET REPRESENTATIVES
# ==========================================

@app.route('/api/representatives', methods=['GET'])
def api_get_representatives():

    conn = get_connection()

    try:
        representatives = conn.execute(
            "SELECT * FROM representatives"
        ).fetchall()

        return jsonify([
            dict(rep) for rep in representatives
        ])

    finally:
        conn.close()


# ==========================================
# API: GET ASSIGNMENTS
# ==========================================

@app.route('/api/assignments', methods=['GET'])
def api_get_assignments():

    conn = get_connection()

    try:
        assignments = conn.execute("""
            SELECT assignments.id,
                   assignments.lead_id,
                   leads.organization,
                   assignments.representative_id,
                   representatives.name AS representative_name,
                   assignments.assigned_date,
                   assignments.status
            FROM assignments
            JOIN leads
                ON assignments.lead_id = leads.id
            JOIN representatives
                ON assignments.representative_id = representatives.id
        """).fetchall()

        return jsonify([
            dict(item) for item in assignments
        ])

    finally:
        conn.close()


# ==========================================
# API: CREATE ASSIGNMENT
# ==========================================

@app.route('/api/assignments', methods=['POST'])
def api_create_assignment():

    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "error": "JSON data is required"
        }), 400

    lead_id = data.get('lead_id')
    representative_id = data.get('representative_id')

    if not lead_id or not representative_id:
        return jsonify({
            "error": "Both IDs are required"
        }), 400

    conn = get_connection()

    try:
        lead = conn.execute(
            "SELECT id FROM leads WHERE id = ?",
            (lead_id,)
        ).fetchone()

        rep = conn.execute("""
            SELECT id FROM representatives
            WHERE id = ? AND availability = 'Available'
        """, (representative_id,)).fetchone()

        if not lead or not rep:
            return jsonify({
                "error": "Invalid lead or unavailable representative"
            }), 404

        already_assigned = conn.execute(
            "SELECT id FROM assignments WHERE lead_id = ?",
            (lead_id,)
        ).fetchone()

        if already_assigned:
            return jsonify({
                "error": "Lead already assigned"
            }), 409

        conn.execute("""
            INSERT INTO assignments
            (lead_id, representative_id, assigned_date, status)
            VALUES (?, ?, ?, ?)
        """, (
            lead_id,
            representative_id,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "Assigned"
        ))

        conn.commit()

        return jsonify({
            "message": "Assignment created successfully"
        }), 201

    finally:
        conn.close()


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == '__main__':

    update_representatives_table()

    app.run(debug=True)