import streamlit as st
import sqlite3
import pandas as pd


def auth(login, pwd):
    conn = sqlite3.connect('DB')
    query = "SELECT login, role, is_blocked FROM users WHERE login = ? AND password = ?"
    df = pd.read_sql(query, conn, params=(login, pwd))
    conn.close()
    return df

#проверка изменения блокировки
def get_user_status(login):
    conn = sqlite3.connect('DB')
    df = pd.read_sql("SELECT is_blocked FROM users WHERE login = ?", conn, params=(login,))
    conn.close()
    return df['is_blocked'].values[0] if not df.empty else None

#изменение блокировки
def set_blocked(login, blocked):
    conn = sqlite3.connect('DB')
    conn.execute("UPDATE users SET is_blocked = ? WHERE login = ?", (1 if blocked else 0, login))
    conn.commit()
    conn.close()

#капча
def puzzle_captcha():
    st.write("Соберите пазл: нажмите кнопки в порядке 1 → 2 → 3 → 4")
    
    if 'puzzle_clicks' not in st.session_state:
        st.session_state.puzzle_clicks = []
    
    correct = [1, 2, 3, 4]
    cols = st.columns(4)
    
    for i, col in enumerate(cols):
        with col:
            if st.button(f"{i+1}", key=f"puzzle_btn_{i}"):
                st.session_state.puzzle_clicks.append(i+1)
    
    if len(st.session_state.puzzle_clicks) == 4:
        if st.session_state.puzzle_clicks == correct:
            st.success("Пазл собран верно!")
            return True
        else:
            st.error("Неверно! Попробуйте ещё раз.")
            st.session_state.puzzle_clicks = []
            return False
    return None

def reset_puzzle():
    st.session_state.puzzle_clicks = []

#админ панель
def admin_panel():
    st.divider()
    st.header("Админ-панель")
    
    tab1, tab2 = st.tabs(["Добавить", "Пользователи"])
    
    with tab1:
        new_login = st.text_input("Логин", key="new_login")
        new_pwd = st.text_input("Пароль", type="password", key="new_pwd")
        new_role = st.selectbox("Роль", ["Пользователь", "Администратор"], key="new_role")
        
        if st.button("Добавить", key="btn_add"):
            if new_login and new_pwd:
                conn = sqlite3.connect('DB')
                exists = pd.read_sql("SELECT 1 FROM users WHERE login = ?", conn, params=(new_login,))
                if not exists.empty:
                    st.error(f"Пользователь '{new_login}' уже существует!")
                else:
                    conn.execute("INSERT INTO users(login,password,full_name,role,is_blocked) VALUES (?, ?,'Не указано', ?, 0)", 
                               (new_login, new_pwd, new_role))
                    conn.commit()
                    st.success(f"Пользователь '{new_login}' добавлен!")
                conn.close()
            else:
                st.warning("Заполните все поля")
    
    with tab2:
        conn = sqlite3.connect('DB')
        users = pd.read_sql("SELECT login, role, is_blocked FROM users", conn)
        conn.close()
        
        for _, row in users.iterrows():
            col1, col2, col3 = st.columns([2, 1, 1])
            with col1:
                st.write(f"**{row['login']}** ({row['role']})")
            with col2:
                status = "Заблокирован" if row['is_blocked'] else "Активен"
                st.write(status)
            with col3:
                btn_text = "Разблокировать" if row['is_blocked'] else "Заблокировать"
                if st.button(btn_text, key=f"toggle_{row['login']}"):
                    set_blocked(row['login'], not row['is_blocked'])
                    st.rerun()

#успешный вход
def user_dashboard():
    user = st.session_state.current_user
    st.success(f"Добро пожаловать, {user['login']}! Роль: {user['role']}")
    
    if user['role'] == 'Администратор':
        admin_panel()
    
    st.divider()

#основная функция
def main():
    st.title("🔐 Авторизация")
    
    #проверка вошел ли пользователь
    if st.session_state.get('logged_in'):
        user_dashboard()
        return  
    
    #счетчик попыток ввода капчи
    for key in ['puzzle_fails', 'pwd_fails', 'puzzle_done']:
        if key not in st.session_state:
            st.session_state[key] = 0 if key != 'puzzle_done' else False
    
    login = st.text_input("Логин", key="inp_login")
    
    #проверка блокировки при вводе логина
    if login and get_user_status(login) == 1:
        st.error("Вы заблокированы. Обратитесь к администратору.")
        return
    
    password = st.text_input("Пароль", type="password", key="inp_pwd")
    
    if not login or not password:
        st.warning("Заполните все поля")
        return
    
    #вызов капчи
    if not st.session_state.puzzle_done:
        result = puzzle_captcha()
        if result is False:
            st.session_state.puzzle_fails += 1
            if st.session_state.puzzle_fails >= 3:
                set_blocked(login, True)
                st.error("Вы заблокированы. Обратитесь к администратору.")
            return
        elif result is True:
            st.session_state.puzzle_done = True
            st.session_state.puzzle_fails = 0
            reset_puzzle()
    
    #кнопка входа
    if st.button("Войти", key="btn_login"):
        user = auth(login, password)
        
        if not user.empty and user['is_blocked'].values[0] == 0:
            st.session_state.logged_in = True
            st.session_state.current_user = {
                'login': user['login'].values[0],
                'role': user['role'].values[0]
            }
            st.session_state.pwd_fails = 0
            st.rerun()  
        else:
            st.session_state.pwd_fails += 1
            st.error("Неверный логин или пароль")
            if st.session_state.pwd_fails >= 3:
                set_blocked(login, True)
                st.error("Вы заблокированы. Обратитесь к администратору.")
            st.session_state.puzzle_done = False
            reset_puzzle()

if __name__ == "__main__":
    main()