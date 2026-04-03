from flask import Flask, render_template, request
import psycopg2
import os

app = Flask(__name__)

DB_NAME = os.environ.get('DB_NAME', 'flights')
DB_USER = os.environ.get('DB_USER', 'kali')
DB_HOST = os.environ.get('DB_HOST', 'localhost')
DB_PORT = os.environ.get('DB_PORT', '5432')
DB_PASS = os.environ.get('DB_PASS', '')

def get_conn():
    # Use Unix socket (no host) to avoid TCP password requirement
    return psycopg2.connect(dbname=DB_NAME, user=DB_USER)

@app.route('/', methods=['GET', 'POST'])
def index():
    flights = None
    error = None
    form = {}

    if request.method == 'POST':
        origin = request.form.get('origin', '').strip().upper()
        dest = request.form.get('dest', '').strip().upper()
        date_from = request.form.get('date_from', '').strip()
        date_to = request.form.get('date_to', '').strip()
        form = {'origin': origin, 'dest': dest, 'date_from': date_from, 'date_to': date_to}

        try:
            conn = get_conn()
            cur = conn.cursor()
            cur.execute("""
                SELECT f.flight_number, f.departure_date,
                       fs.origin_code, fs.dest_code, fs.departure_time
                FROM Flight f
                JOIN FlightService fs ON f.flight_number = fs.flight_number
                WHERE fs.origin_code = %s
                  AND fs.dest_code = %s
                  AND f.departure_date BETWEEN %s AND %s
                ORDER BY f.departure_date, fs.departure_time
            """, (origin, dest, date_from, date_to))
            flights = cur.fetchall()
            cur.close()
            conn.close()
        except Exception as e:
            error = str(e)

    return render_template('index.html', flights=flights, error=error, form=form)

@app.route('/flight')
def flight_detail():
    flight_number = request.args.get('fn', '')
    departure_date = request.args.get('date', '')
    info = None
    error = None

    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("""
            SELECT f.flight_number, f.departure_date, f.plane_type,
                   a.capacity,
                   COUNT(b.pid) AS booked
            FROM Flight f
            JOIN Aircraft a ON f.plane_type = a.plane_type
            LEFT JOIN Booking b ON b.flight_number = f.flight_number
                               AND b.departure_date = f.departure_date
            WHERE f.flight_number = %s AND f.departure_date = %s
            GROUP BY f.flight_number, f.departure_date, f.plane_type, a.capacity
        """, (flight_number, departure_date))
        row = cur.fetchone()
        if row:
            fn, dep_date, plane, capacity, booked = row
            info = {
                'flight_number': fn,
                'departure_date': dep_date,
                'plane_type': plane,
                'capacity': capacity,
                'booked': booked,
                'available': capacity - booked
            }
        cur.close()
        conn.close()
    except Exception as e:
        error = str(e)

    return render_template('flight_detail.html', info=info, error=error)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
