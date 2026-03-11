from flask import Flask, render_template, request, redirect, url_for, abort, session, flash
from reset import reset_database
import model
import qrcode
import base64
import os
from io import BytesIO
from dotenv import load_dotenv
from functools import wraps

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "turfease-secret-change-me")

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

# Auto-generate DB and slots on startup
with app.app_context():
    model.generate_slots()

# ── Admin login guard ────────────────────────────────────────────
def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated

# ── Public routes ────────────────────────────────────────────────
@app.route('/')
def index():
    dates = model.get_dates()
    return render_template('index.html', dates=dates)

@app.route('/slots', methods=['POST'])
def slots():
    selected_date = request.form.get('selected_date')
    slots = model.get_available_slots(selected_date)
    return render_template('slots.html', slots=slots, selected_date=selected_date)

@app.route('/book', methods=['POST'])
def book():
    slot_id  = request.form.get('slot_id')
    name     = request.form.get('name')
    phone    = request.form.get('phone')
    date     = request.form.get('date')

    booking_ref = model.book_slot(slot_id, name, phone)
    if booking_ref:
        share_url = request.host_url + "booking/" + booking_ref
        img = qrcode.make(share_url)
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        qr_img_base64 = base64.b64encode(buffer.getvalue()).decode()
        return render_template('result.html', success=True, name=name, date=date,
                               qr_img=qr_img_base64, booking_ref=booking_ref,
                               share_url=share_url, phone=phone)
    else:
        return render_template('result.html', success=False, name=name, date=date)

@app.route('/booking/<ref>')
def view_booking(ref):
    booking = model.get_booking_by_ref(ref.upper())
    if not booking:
        abort(404)
    return render_template('booking_view.html', booking=booking)

@app.route('/cancel/<ref>', methods=['POST'])
def cancel(ref):
    model.cancel_booking(ref.upper())
    return redirect(url_for('index'))

# ── Admin routes ─────────────────────────────────────────────────
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    error = None
    if request.method == 'POST':
        if request.form.get('password') == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        error = "Incorrect password. Try again."
    return render_template('admin_login.html', error=error)

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('admin_login'))

@app.route('/admin')
@admin_required
def admin_dashboard():
    filter_date   = request.args.get('date', '')
    filter_status = request.args.get('status', 'all')   # all | booked | available
    search        = request.args.get('search', '').strip().lower()
    page          = max(1, int(request.args.get('page', 1)))
    per_page      = 10

    all_slots = model.get_all_slots_with_status()
    stats     = model.get_stats()

    # Filter
    filtered = all_slots
    if filter_date:
        filtered = [s for s in filtered if s['slot_date'] == filter_date]
    if filter_status == 'booked':
        filtered = [s for s in filtered if s['booked_by']]
    elif filter_status == 'available':
        filtered = [s for s in filtered if not s['booked_by']]
    if search:
        filtered = [s for s in filtered if
                    search in (s['booked_by'] or '').lower() or
                    search in (s['phone'] or '').lower() or
                    search in (s['booking_ref'] or '').lower()]

    total_pages = max(1, (len(filtered) + per_page - 1) // per_page)
    page = min(page, total_pages)
    paginated = filtered[(page - 1) * per_page : page * per_page]

    dates = model.get_dates()
    return render_template('admin_dashboard.html',
        slots=paginated,
        stats=stats,
        dates=dates,
        filter_date=filter_date,
        filter_status=filter_status,
        search=request.args.get('search', ''),
        page=page,
        total_pages=total_pages,
        total_filtered=len(filtered),
    )

@app.route('/admin/cancel/<ref>', methods=['POST'])
@admin_required
def admin_cancel(ref):
    model.admin_cancel_booking(ref.upper())
    flash(f"Booking {ref.upper()} cancelled successfully.", "success")
    return redirect(request.referrer or url_for('admin_dashboard'))

@app.route('/admin/reset', methods=['POST'])
@admin_required
def admin_reset():
    reset_database()
    model.generate_slots()
    flash("Database reset and slots re-initialized!", "success")
    return redirect(url_for('admin_dashboard'))

# Keep old /reset route redirecting to new admin
@app.route('/reset')
def reset():
    return redirect(url_for('admin_login'))

if __name__ == '__main__':
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
