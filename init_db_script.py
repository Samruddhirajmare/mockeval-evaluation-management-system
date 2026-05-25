import os
import pymysql

def init_db():
    connection = pymysql.connect(
        host='localhost',
        user='root',
        password='root0770',
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )
    
    try:
        with connection.cursor() as cursor:
            # Read schema.sql
            with open('schema.sql', 'r') as f:
                sql_script = f.read()
            
            # Split by ';' to execute commands separately
            commands = sql_script.split(';')
            for command in commands:
                command = command.strip()
                if command:
                    cursor.execute(command)
            
        connection.commit()
        print("Database initialized successfully.")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        connection.close()

if __name__ == '__main__':
    init_db()
