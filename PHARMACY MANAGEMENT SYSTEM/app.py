from flask import Flask, render_template, request, redirect, url_for, session
import mysql.connector
from mysql.connector import Error
from decimal import Decimal

app = Flask(__name__)
app.secret_key = 'your_secret_key'

def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="shruti@sql17",
            database="PMS"
        )
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

@app.route('/')
def home():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login():
    connection = get_db_connection()
    if not connection:
        return "<h3>Database connection error. Please try again later.</h3>"
    
    cursor = connection.cursor(dictionary=True)
    try:
        emp_id = request.form['employee_id']
        emp_pass = request.form['employee_password']
        query = "SELECT * FROM EMPLOYEE WHERE Emp_ID = %s AND Emp_Pass = %s"
        cursor.execute(query, (emp_id, emp_pass))
        employee = cursor.fetchone()
        if employee:
            session['emp_id'] = employee['Emp_ID']
            session['emp_name'] = employee['Emp_Name']
            return redirect(url_for('dashboard'))
        else:
            return "<h3>Invalid Login. <a href='/'>Try Again</a></h3>"
    except Error as e:
        return f"<h3>Database error: {str(e)}</h3>"
    finally:
        cursor.close()
        connection.close()

@app.route('/dashboard')
def dashboard():
    if 'emp_id' not in session:
        return redirect(url_for('home'))
    return render_template('dashboard.html')

@app.route('/inventory')
def inventory():
    if 'emp_id' not in session:
        return redirect(url_for('home'))
    
    connection = get_db_connection()
    if not connection:
        return "<h3>Database connection error. Please try again later.</h3>"
    
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM INVENTORY")
        inventory_data = cursor.fetchall()
        return render_template('inventory.html', inventory=inventory_data)
    except Error as e:
        return f"<h3>Database error: {str(e)}</h3>"
    finally:
        cursor.close()
        connection.close()

# Route for deleting an inventory item
@app.route('/delete_inventory/<int:item_id>', methods=['GET'])
def delete_inventory(item_id):
    connection = get_db_connection()
    if not connection:
        return "<h3>Database connection error. Please try again later.</h3>"
    
    cursor = connection.cursor(dictionary=True)
    try:
        # First check if the item is referenced in the employee table
        cursor.execute("SELECT COUNT(*) as count FROM EMPLOYEE WHERE Inventory_ID = %s", (item_id,))
        result = cursor.fetchone()
        
        if result['count'] > 0:
            # If the item is referenced, show an error message
            return "<h3>Cannot delete this item as it is currently assigned to employees. <a href='/inventory'>Go Back</a></h3>"
        
        # If not referenced, proceed with deletion
        cursor.execute("DELETE FROM INVENTORY WHERE Inventory_ID = %s", (item_id,))
        connection.commit()
        return redirect(url_for('inventory'))
    except Error as e:
        return f"<h3>Error: {str(e)}. <a href='/inventory'>Go Back</a></h3>"
    finally:
        cursor.close()
        connection.close()

# Route for adding a new inventory item
@app.route('/add_inventory', methods=['GET', 'POST'])
def add_inventory():
    if request.method == 'POST':
        connection = get_db_connection()
        if not connection:
            return "<h3>Database connection error. Please try again later.</h3>"
        
        cursor = connection.cursor(dictionary=True)
        try:
            # Get the next available Inventory_ID
            cursor.execute("SELECT MAX(Inventory_ID) as max_id FROM INVENTORY")
            result = cursor.fetchone()
            new_inventory_id = result['max_id'] + 1 if result['max_id'] else 101

            # Get the next available Drug_ID
            cursor.execute("SELECT MAX(Drug_ID) as max_id FROM INVENTORY")
            result = cursor.fetchone()
            new_drug_id = result['max_id'] + 1 if result['max_id'] else 501

            # Get form data
            drug_name = request.form['drug_name']
            quantity = request.form['quantity']
            category = request.form['category']
            expiry = request.form['expiry']
            selling_price = request.form['selling_price']

            # Insert into INVENTORY table
            cursor.execute("""
                INSERT INTO INVENTORY (Inventory_ID, Drug_ID, Drug_Name, Expiry, Quantity, Category, Selling_Price)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (new_inventory_id, new_drug_id, drug_name, expiry, quantity, category, selling_price))
            connection.commit()
            return redirect(url_for('inventory'))
        except Error as e:
            return f"<h3>Error: {str(e)}. <a href='/inventory'>Go Back</a></h3>"
        finally:
            cursor.close()
            connection.close()

    return render_template('add_inventory.html')

@app.route('/customer', methods=['GET', 'POST'])
def customer():
    if 'emp_id' not in session:
        return redirect(url_for('home'))
    
    connection = get_db_connection()
    if not connection:
        return "<h3>Database connection error. Please try again later.</h3>"
    
    cursor = connection.cursor(dictionary=True)
    try:
        if request.method == 'POST':
            # Get form data
            name = request.form['customer_name']
            medical_condition = request.form['medical_condition']
            weight = float(request.form['weight'])
            age = int(request.form['age'])
            gender = request.form['gender']
            city = request.form['city']
            street_no = request.form['street_no']
            state = request.form['state']
            emergency = request.form['emergency_contact']

            # Get new customer ID
            cursor.execute("SELECT MAX(Cust_ID) as max_id FROM CUSTOMER")
            result = cursor.fetchone()
            new_id = result['max_id'] + 1 if result['max_id'] else 201

            # Insert customer data
            insert_query = """
            INSERT INTO CUSTOMER (Cust_ID, Cust_Name, Medical_Condition, Weight, Age, Gender, City, Street_No, State, Emp_ID)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(insert_query, (new_id, name, medical_condition, weight, age, gender, city, street_no, state, session['emp_id']))
            connection.commit()

            # Insert emergency contact
            insert_ec = """
            INSERT INTO EMERGENCY_CONTACT (Cust_ID, Relation, Contact_Name, Email_ID, Phone_No)
            VALUES (%s, 'Unknown', %s, '', %s)
            """
            cursor.execute(insert_ec, (new_id, name, emergency))
            connection.commit()
            return redirect(url_for('dashboard'))
        return render_template('customer.html')
    except Error as e:
        return f"<h3>Error: {str(e)}. <a href='/dashboard'>Go Back</a></h3>"
    finally:
        cursor.close()
        connection.close()

@app.route('/view_customers')
def view_customers():
    connection = get_db_connection()
    if not connection:
        return "<h3>Database connection error. Please try again later.</h3>"
    
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM CUSTOMER")
        customers = cursor.fetchall()
        return render_template('view_customers.html', customers=customers)
    except Error as e:
        return f"<h3>Error: {str(e)}. <a href='/dashboard'>Go Back</a></h3>"
    finally:
        cursor.close()
        connection.close()

@app.route('/prescription', methods=['GET', 'POST'])
def prescription():
    if 'emp_id' not in session:
        return redirect(url_for('home'))
    
    connection = get_db_connection()
    if not connection:
        return "<h3>Database connection error. Please try again later.</h3>"
    
    cursor = connection.cursor(dictionary=True)
    try:
        if request.method == 'POST':
            cust_id = request.form['cust_id']
            inventory_id = request.form['med_id']
            # Convert dosage_per_kg to Decimal
            dosage_per_kg = Decimal(request.form['dosage_per_kg'])
            
            # Get customer's details including medical condition and weight
            cursor.execute("""
                SELECT C.Cust_ID, C.Cust_Name, C.Medical_Condition, C.Weight
                FROM CUSTOMER C
                WHERE C.Cust_ID = %s
            """, (cust_id,))
            customer = cursor.fetchone()
            
            if not customer:
                return "<h3>Customer not found. <a href='/prescription'>Go Back</a></h3>"
            
            # Get medication details
            cursor.execute("""
                SELECT I.Drug_Name
                FROM INVENTORY I
                WHERE I.Inventory_ID = %s
            """, (inventory_id,))
            medication = cursor.fetchone()
            
            if not medication:
                return "<h3>Medication not found. <a href='/prescription'>Go Back</a></h3>"
            
            # Convert weight to Decimal and calculate dosage
            weight = Decimal(str(customer['Weight']))
            calculated_dosage = weight * dosage_per_kg
            
            # Check if prescription already exists
            cursor.execute("""
                SELECT * FROM PRESCRIPTION 
                WHERE Cust_ID = %s AND Inventory_ID = %s
            """, (cust_id, inventory_id))
            existing_prescription = cursor.fetchone()
            
            if existing_prescription:
                # Update existing prescription
                update_query = """
                UPDATE PRESCRIPTION 
                SET Calculated_Dosage = %s
                WHERE Cust_ID = %s AND Inventory_ID = %s
                """
                cursor.execute(update_query, (calculated_dosage, cust_id, inventory_id))
            else:
                # Insert new prescription
                insert_query = """
                INSERT INTO PRESCRIPTION 
                (Cust_ID, Inventory_ID, Drug_ID, Drug_Name, Calculated_Dosage)
                VALUES (%s, %s, %s, %s, %s)
                """
                cursor.execute(insert_query, (cust_id, inventory_id, inventory_id, medication['Drug_Name'], calculated_dosage))
            
            connection.commit()
            
            # Prepare the prescription details
            prescription_details = {
                'Cust_ID': customer['Cust_ID'],
                'Cust_Name': customer['Cust_Name'],
                'Medical_Condition': customer['Medical_Condition'],
                'Drug_Name': medication['Drug_Name'],
                'Calculated_Dosage': calculated_dosage
            }
            
            return render_template('prescription_details.html', prescription=prescription_details)
        
        # For GET request, fetch customers and medications for dropdowns
        cursor.execute("SELECT Cust_ID, Cust_Name FROM CUSTOMER")
        customers = cursor.fetchall()
        
        cursor.execute("SELECT Inventory_ID, Drug_Name FROM INVENTORY")
        medications = cursor.fetchall()
        
        return render_template('prescription.html', customers=customers, medications=medications)
    except Error as e:
        return f"<h3>Error: {str(e)}. <a href='/dashboard'>Go Back</a></h3>"
    finally:
        cursor.close()
        connection.close()

@app.route('/view_prescription/<int:prescription_id>')
def view_prescription(prescription_id):
    if 'emp_id' not in session:
        return redirect(url_for('home'))
    
    connection = get_db_connection()
    if not connection:
        return "<h3>Database connection error. Please try again later.</h3>"
    
    cursor = connection.cursor(dictionary=True)
    try:
        # Get prescription details with customer and medication information
        query = """
        SELECT 
            P.*,
            C.Cust_Name, C.Medical_Condition, C.Weight, C.Age, C.Gender,
            I.Drug_Name, I.Category, I.Expiry,
            E.Contact_Name as Emergency_Contact, E.Phone_No as Emergency_Phone
        FROM PRESCRIPTION P
        JOIN CUSTOMER C ON P.Cust_ID = C.Cust_ID
        JOIN INVENTORY I ON P.Inventory_ID = I.Inventory_ID
        LEFT JOIN EMERGENCY_CONTACT E ON C.Cust_ID = E.Cust_ID
        WHERE P.Prescription_ID = %s
        """
        cursor.execute(query, (prescription_id,))
        prescription = cursor.fetchone()
        
        if not prescription:
            return "<h3>Prescription not found. <a href='/dashboard'>Go Back</a></h3>"
        
        return render_template('view_prescription.html', prescription=prescription)
    except Error as e:
        return f"<h3>Error: {str(e)}. <a href='/dashboard'>Go Back</a></h3>"
    finally:
        cursor.close()
        connection.close()

@app.route('/prescription_report')
def prescription_report():
    if 'emp_id' not in session:
        return redirect(url_for('home'))
    
    connection = get_db_connection()
    if not connection:
        return "<h3>Database connection error. Please try again later.</h3>"
    
    cursor = connection.cursor(dictionary=True)
    try:
        query = """
        SELECT C.Cust_ID, C.Cust_Name, C.Medical_Condition, P.Calculated_Dosage
        FROM CUSTOMER C
        JOIN PRESCRIPTION P ON C.Cust_ID = P.Cust_ID
        """
        cursor.execute(query)
        report = cursor.fetchall()
        return render_template('prescription_report.html', report=report)
    except Error as e:
        return f"<h3>Error: {str(e)}. <a href='/dashboard'>Go Back</a></h3>"
    finally:
        cursor.close()
        connection.close()

@app.route('/subquery_feature')
def subquery_feature():
    if 'emp_id' not in session:
        return redirect(url_for('home'))
    
    connection = get_db_connection()
    if not connection:
        return "<h3>Database connection error. Please try again later.</h3>"
    
    cursor = connection.cursor(dictionary=True)
    try:
        # Example 1: Customers with more than 1 emergency contact
        query = """
        SELECT C.* FROM CUSTOMER C WHERE C.Cust_ID IN (
            SELECT Cust_ID FROM EMERGENCY_CONTACT 
            GROUP BY Cust_ID 
            HAVING COUNT(*) > 1
        )
        """
        cursor.execute(query)
        data = cursor.fetchall()
        return render_template('subquery.html', data=data)
    except Error as e:
        return f"<h3>Error: {str(e)}. <a href='/dashboard'>Go Back</a></h3>"
    finally:
        cursor.close()
        connection.close()

@app.route('/emergency_contacts')
def emergency_contacts():
    if 'emp_id' not in session:
        return redirect(url_for('home'))
    
    connection = get_db_connection()
    if not connection:
        return "<h3>Database connection error. Please try again later.</h3>"
    
    cursor = connection.cursor(dictionary=True)
    try:
        # Query to get customer details with emergency contact count
        query = """
        SELECT C.*, 
               (SELECT COUNT(*) FROM EMERGENCY_CONTACT EC WHERE EC.Cust_ID = C.Cust_ID) as Emergency_Contact_Count
        FROM CUSTOMER C
        ORDER BY Emergency_Contact_Count DESC
        """
        cursor.execute(query)
        data = cursor.fetchall()
        return render_template('emergency_contacts.html', data=data)
    except Error as e:
        return f"<h3>Error: {str(e)}. <a href='/dashboard'>Go Back</a></h3>"
    finally:
        cursor.close()
        connection.close()

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True)
