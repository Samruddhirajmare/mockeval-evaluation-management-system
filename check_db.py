import os
import sys

# add parent dir so we can import db
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from db import execute_query

res = execute_query("DESCRIBE users", fetch=True)
for row in res:
    print(row)
