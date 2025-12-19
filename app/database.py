import mysql.connector

def get_connection():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="your password",
        database="blood_donor_finder",
        auth_plugin="mysql_native_password"
    )
    print("✅ CONNECTED TO DATABASE:", conn.database)
    return conn
