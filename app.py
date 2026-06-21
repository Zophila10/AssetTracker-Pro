import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

# Ensure the local data storage environment directory exists
DATABASE_DIR = os.path.join(os.getcwd(), 'data')
if not os.path.exists(DATABASE_DIR):
    os.makedirs(DATABASE_DIR)

DATABASE_PATH = os.path.join(DATABASE_DIR, 'database.db')

def get_db_connection():
    """
    Establishes a connection to the SQLite database.
    Configures row factory output to return dictionary-like access models.
    """
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """
    Initializes the local relational database schema tables.
    Creates tables for system assets, bookings, and linked rental line items.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create the master physical inventory assets table structure
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT,
            serial_number TEXT,
            total_qty INTEGER DEFAULT 1,
            unit_price REAL DEFAULT 0.0
        )
    ''')
    
    # Create the central booking transaction master record layout
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT NOT NULL,
            client_surname TEXT NOT NULL,
            client_email TEXT,
            client_cell TEXT,
            client_address TEXT,
            date_out TEXT NOT NULL,
            date_due TEXT NOT NULL,
            manual_cost REAL DEFAULT 0.0,
            status TEXT DEFAULT 'Active'
        )
    ''')
    
    # Create the itemized associative mapping entity table for multi-item checkout operations
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS booking_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id INTEGER NOT NULL,
            asset_id INTEGER NOT NULL,
            qty_booked INTEGER NOT NULL,
            FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE CASCADE,
            FOREIGN KEY (asset_id) REFERENCES assets (id)
        )
    ''')
    
    conn.commit()
    conn.close()

# Execute structural application schema initialization routines
init_db()

@app.route('/')
def index():
    """
    Renders the primary inventory interface view.
    Calculates dynamic asset quantities based on current open booking variables.
    """
    conn = get_db_connection()
    
    # Pull total registered assets list
    raw_assets = conn.execute('SELECT * FROM assets').fetchall()
    
    # Aggregate checked out equipment items from active rental profiles
    active_loans = conn.execute('''
        SELECT bi.asset_id, SUM(bi.qty_booked) as outstanding_qty
        FROM booking_items bi
        JOIN bookings b ON bi.booking_id = b.id
        WHERE b.status = 'Active'
        GROUP BY bi.asset_id
    ''').fetchall()
    
    conn.close()
    
    loan_map = {row['asset_id']: row['outstanding_qty'] for row in active_loans}
    
    assets_processed = []
    for asset in raw_assets:
        asset_id = asset['id']
        unavailable = loan_map.get(asset_id, 0)
        available_qty = max(0, asset['total_qty'] - unavailable)
        
        assets_processed.append({
            'id': asset['id'],
            'name': asset['name'],
            'category': asset['category'],
            'serial_number': asset['serial_number'],
            'total_qty': asset['total_qty'],
            'available_qty': available_qty,
            'unit_price': asset['unit_price']
        })
        
    return render_template('inventory.html', assets=assets_processed)

@app.route('/add_asset', methods=['POST'])
def add_asset():
    """
    Appends a new equipment resource unit configuration profile to the system store ledger.
    """
    name = request.form['name']
    category = request.form['category']
    serial = request.form['serial_number']
    qty = int(request.form['total_qty'])
    price = float(request.form['unit_price'])
    
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO assets (name, category, serial_number, total_qty, unit_price)
        VALUES (?, ?, ?, ?, ?)
    ''', (name, category, serial, qty, price))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/bookings')
def bookings():
    """
    Renders the outward booking panel, passing active records, past logs, and item lists.
    """
    conn = get_db_connection()
    
    # Compute active lists for the selection lookup elements
    raw_assets = conn.execute('SELECT * FROM assets').fetchall()
    active_loans = conn.execute('''
        SELECT bi.asset_id, SUM(bi.qty_booked) as outstanding_qty
        FROM booking_items bi
        JOIN bookings b ON bi.booking_id = b.id
        WHERE b.status = 'Active'
        GROUP BY bi.asset_id
    ''').fetchall()
    
    loan_map = {row['asset_id']: row['outstanding_qty'] for row in active_loans}
    assets_processed = []
    for asset in raw_assets:
        available_qty = max(0, asset['total_qty'] - loan_map.get(asset['id'], 0))
        assets_processed.append({
            'id': asset['id'],
            'name': asset['name'],
            'available_qty': available_qty
        })

    # Retrieve all distinct database booking entry sets
    bookings_rows = conn.execute('SELECT * FROM bookings').fetchall()
    
    active_bookings = []
    past_bookings = []
    
    for b_row in bookings_rows:
        b_id = b_row['id']
        
        # Populate nested arrays with structural information mapping to individual asset specs
        items_query = conn.execute('''
            SELECT bi.qty_booked, a.name as asset_name, a.unit_price
            FROM booking_items bi
            JOIN assets a ON bi.asset_id = a.id
            WHERE bi.booking_id = ?
        ''', (b_id,)).fetchall()
        
        items_list = []
        booking_value = 0.0
        for i in items_query:
            items_list.append({
                'qty_booked': i['qty_booked'],
                'asset_name': i['asset_name'],
                'unit_price': i['unit_price']
            })
            booking_value += (i['qty_booked'] * i['unit_price'])
            
        b_data = {
            'id': b_row['id'],
            'client_name': b_row['client_name'],
            'client_surname': b_row['client_surname'],
            'client_email': b_row['client_email'],
            'client_cell': b_row['client_cell'],
            'client_address': b_row['client_address'],
            'date_out': b_row['date_out'],
            'date_due': b_row['date_due'],
            'manual_cost': b_row['manual_cost'],
            'booking_value': booking_value,
            'items_list': items_list
        }
        
        if b_row['status'] == 'Active':
            active_bookings.append(b_data)
        else:
            past_bookings.append(b_data)
            
    conn.close()
    return render_template('bookings.html', assets=assets_processed, active_bookings=active_bookings, past_bookings=past_bookings)

@app.route('/book_out', methods=['POST'])
def book_out():
    """
    Compiles client application payload details and maps transactional multi-asset associations.
    """
    c_name = request.form['client_name']
    c_surname = request.form['client_surname']
    c_email = request.form['client_email']
    c_cell = request.form['client_cell']
    c_address = request.form['client_address']
    d_out = request.form['date_out']
    d_due = request.form['date_due']
    m_cost = float(request.form['manual_cost'])
    
    asset_ids = request.form.getlist('asset_ids[]')
    quantities = request.form.getlist('quantities[]')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO bookings (client_name, client_surname, client_email, client_cell, client_address, date_out, date_due, manual_cost, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Active')
    ''', (c_name, c_surname, c_email, c_cell, c_address, d_out, d_due, m_cost))
    
    booking_id = cursor.lastrowid
    
    for a_id, qty in zip(asset_ids, quantities):
        if a_id and qty:
            cursor.execute('''
                INSERT INTO booking_items (booking_id, asset_id, qty_booked)
                VALUES (?, ?, ?)
            ''', (booking_id, int(a_id), int(qty)))
            
    conn.commit()
    conn.close()
    return redirect(url_for('bookings'))

@app.route('/book_in/<int:booking_id>', methods=['POST'])
def book_in(booking_id):
    """
    Updates status conditions shifting records from ongoing active state pools to historical archives.
    """
    conn = get_db_connection()
    conn.execute("UPDATE bookings SET status = 'Returned' WHERE id = ?", (booking_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('bookings'))

@app.route('/delete_booking/<int:booking_id>', methods=['POST'])
def delete_booking(booking_id):
    """
    Permanently purges structural log items and dependent row links from storage indexes.
    """
    conn = get_db_connection()
    conn.execute('DELETE FROM bookings WHERE id = ?', (booking_id,))
    conn.execute('DELETE FROM booking_items WHERE booking_id = ?', (booking_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('bookings'))

@app.route('/reports')
def reports():
    """
    Analyzes historical database metrics using Pandas to display structural 
    business intelligence, financial analytics, and item utility vectors.
    """
    conn = get_db_connection()
    
    # Extract total transaction variables for tabular processing
    bookings_query = conn.execute('''
        SELECT b.id as booking_id, b.manual_cost, b.status, b.date_out,
               b.client_name || ' ' || b.client_surname as client_full_name,
               bi.qty_booked, a.name as asset_name, a.category as asset_category, a.unit_price
        FROM bookings b
        LEFT JOIN booking_items bi ON b.id = bi.booking_id
        LEFT JOIN assets a ON bi.asset_id = a.id
    ''').fetchall()
    
    conn.close()
    
    # Establish fallback structures if the ledger database is completely empty
    if not bookings_query:
        return render_template('reports.html', 
                               metrics={'total_revenue': 0, 'active_loans': 0, 'total_items_moved': 0, 'avg_contract_value': 0},
                               category_analysis=[], client_analysis=[])
                               
    # Load dataset into a Pandas DataFrame for computational execution
    data_list = [dict(row) for row in bookings_query]
    import pandas as pd
    df = pd.DataFrame(data_list)
    
    # 1. Compute Top-Line High-Level Operational Metrics
    total_revenue = df.drop_duplicates(subset=['booking_id'])['manual_cost'].sum()
    active_loans_count = df[df['status'] == 'Active'].drop_duplicates(subset=['booking_id']).shape[0]
    total_items_moved = df['qty_booked'].fillna(0).sum()
    
    distinct_bookings = df.drop_duplicates(subset=['booking_id'])
    avg_contract_value = distinct_bookings['manual_cost'].mean() if not distinct_bookings.empty else 0

    metrics = {
        'total_revenue': round(total_revenue, 2),
        'active_loans': int(active_loans_count),
        'total_items_moved': int(total_items_moved),
        'avg_contract_value': round(avg_contract_value, 2)
    }

    # 2. Category Utility and Valuation Matrix Analytics
    category_analysis = []
    if 'asset_category' in df.columns and not df['asset_category'].isna().all():
        df['item_total_value'] = df['qty_booked'] * df['unit_price']
        cat_group = df.groupby('asset_category').agg(
            total_qty_booked=('qty_booked', 'sum'),
            estimated_stock_value=('item_total_value', 'sum')
        ).reset_index()
        category_analysis = cat_group.to_dict(orient='records')

    # 3. Client Valuation Ledger Rankings
    client_analysis = []
    if 'client_full_name' in df.columns:
        client_group = df.drop_duplicates(subset=['booking_id']).groupby('client_full_name').agg(
            total_bookings=('booking_id', 'count'),
            total_spend=('manual_cost', 'sum')
        ).sort_values(by='total_spend', ascending=False).reset_index()
        client_analysis = client_group.to_dict(orient='records')

    return render_template('reports.html', 
                           metrics=metrics, 
                           category_analysis=category_analysis, 
                           client_analysis=client_analysis)

if __name__ == '__main__':
    app.run(debug=True)
