import pandas as pd
import sqlite3

df = pd.read_json('Заказчики.json') #считывание файла с данными
conn = sqlite3.connect('DB') #подключение к базе данных
df.to_sql('customer',conn,if_exists='append',index=False) #выполнение функции

