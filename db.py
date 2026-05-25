import pymysql
import pymysql.cursors

def get_db_connection():
    try:
        connection = pymysql.connect(
            host='localhost',
            user='root',
            password='root0770', # Default MySQL password
            database='mock_eval_db',
            cursorclass=pymysql.cursors.DictCursor
        )
        return connection
    except Exception as e:
        print(f"Error while connecting to MySQL: {e}")
        return None

def close_db_connection(connection, cursor=None):
    if cursor:
        cursor.close()
    if connection and connection.open:
        connection.close()

def execute_query(query, params=(), commit=False, fetch=False):
    connection = get_db_connection()
    if not connection:
        return None
    
    cursor = connection.cursor()
    result = None
    try:
        cursor.execute(query, params)
        if commit:
            connection.commit()
            result = cursor.rowcount
        elif fetch:
            result = cursor.fetchall()
        else:
            result = cursor.fetchone()
    except Exception as e:
        print(f"Query error: {e}")
    finally:
        close_db_connection(connection, cursor)
    return result
