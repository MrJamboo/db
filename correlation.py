from config import *
import sqlite3


class DB:
    def __init__(self):
        conn = sqlite3.connect('db.db')
        self.c = conn.cursor()
        conn.commit()

db = DB()


class Linear:
    def __init__(self):
        pass

d = ' 1c'
d = d[:1] + '\n' + d[1:]
print(d)