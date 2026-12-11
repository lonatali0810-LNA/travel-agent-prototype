import streamlit as st
import pandas as pd
import random
import re
import os 
from datetime import datetime, timedelta

# 1. Настройка страницы
st.set_page_config(page_title="AI Тревел-Агент Валера", page_icon="✈️", layout="wide")

# 2. Загрузка данных
@st.cache_data
def load_data():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    hotels_path = os.path.join(script_dir, 'hotels_dictionary_small.csv')
    flights_path = os.path.join(script_dir, 'flights_mock.csv')
    transfers_path = os.path.join(script_dir, 'transfers_mock.csv')
    
    hotels = pd.read_csv(hotels_path, encoding='utf-8')
    flights = pd.read_csv(flights_path, encoding='utf-8')
    transfers = pd.read_csv(transfers_path, encoding='utf-8')
    return hotels, flights, transfers

try:
    df_hotels, df_flights, df_transfers = load_data()
except Exception as e:
    st.error(f"❌ Ошибка при загрузке данных: {e}")
    st.stop()

# Вспомогательная функция для звезд
def format_stars(stars):
    if pd.isna(stars) or stars == -1 or stars == -1.0:
        return "без звезд"
    return f"{int(stars)}*"

# 3. Инициализация сессии (память Валеры)
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'selected_package' not in st.session_state:
    st.session_state.selected_package = None
if 'user_data' not in st.session_state:
    st.session_state.user_data = {
        'goal': None,
        'company': None,
        'city': None,
        'days': None,
        'budget': None
    }
if 'greeting_shown' not in st.session_state:
    st.session_state.greeting_shown = False
if 'waiting_for_alternative' not in st.session_state:
    st.session_state.waiting_for_alternative = False

# 4. Интерфейс чата (с красивым заголовком)
st.markdown("""
<div style="background: linear-gradient(135deg, #4A90D9, #6BB5E8); padding: 20px; border-radius: 12px; text-align: center; margin-bottom: 20px;">
<h1 style="color: white; margin: 0;">✈️ AI Тревел-Агент Валера</h1>
</div>
""", unsafe_allow_html=True)

st.caption("Опишите, куда хотите поехать, и я соберу для вас готовый тур.")

# Выводим историю сообщений
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Приветствие Валеры при первом запуске
if not st.session_state.greeting_shown:
    greetings = [
        "Привет! Куда хочешь отправиться?",
        "Привет! Ты еще дома... пора отдохнуть! 😎",
        "Привет! Куда мечтаешь поехать?",
        "Добро пожаловать! Какое путешествие планируем сегодня?",
        "Сегодня отличный день для новых маршрутов. Куда полетим на этот раз?",
        "Не пора ли подобрать идеальное место для отдыха?",
        "Время открывать новое! О чем мечтаешь — о пляжах, горах или приключениях?"
    ]
    greeting = random.choice(greetings)
    st.session_state.messages.append({"role": "assistant", "content": greeting})
    st.session_state.greeting_shown = True
    with st.chat_message("assistant"):
        st.markdown(greeting)

# 5. Ввод пользователя
if prompt := st.chat_input("Напишите, что вы хотите..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    text = prompt.lower()
    ud = st.session_state.user_data
    
    # --- Проверка на согласие с альтернативой ---
    if st.session_state.waiting_for_alternative:
        if any(w in text for w in ['да', 'покажи', 'давай', 'хочу', 'конечно']):
            st.session_state.waiting_for_alternative = False
            st.session_state.messages.append({"role": "assistant", "content": "Отлично! Вот самые доступные варианты, которые я смог найти (они немного превышают ваш бюджет):"})
            st.rerun()
        else:
            st.session_state.waiting_for_alternative = False

    # 1. Парсим ввод пользователя
    if not ud['goal']:
        if any(w in text for w in ['море', 'пляж', 'побережье']):
            ud['goal'] = 'море'
        elif any(w in text for w in ['горы', 'поход', 'треккинг']):
            ud['goal'] = 'горы'
        elif any(w in text for w in ['санаторий', 'лечение', 'спа']):
            ud['goal'] = 'санаторий'
            
    if not ud['company']:
        if any(w in text for w in ['дет', 'ребен', 'сын', 'дочь']):
            ud['company'] = 'с детьми'
        elif any(w in text for w in ['муж', 'жена', 'девушк', 'парень', 'парня', 'вдвоем']):
            ud['company'] = 'пара'
        elif any(w in text for w in ['подруг', 'друз']):
            ud['company'] = 'с друзьями'
        elif any(w in text for w in ['мам', 'пап']):
            ud['company'] = 'с родителями'
            
    known_cities = df_hotels['city'].dropna().unique()
    found_city = next((c for c in known_cities if c.lower() in text), None)
    if found_city:
        ud['city'] = found_city
        
    # Улучшенный парсинг чисел (бюджет и дни)
    raw_numbers = re.findall(r'\d[\d\s]*\d|\d', text)
    numbers = [int(n.replace(' ', '')) for n in raw_numbers]
    
    if numbers:
        budget_keywords = ['бюджет', 'руб', 'тыс', 'стоит', 'цена']
        days_keywords = ['дн', 'дней', 'суток', 'день']
        
        for num in numbers:
            if not ud['budget'] and any(k in text for k in budget_keywords):
                ud['budget'] = num
            elif not ud['days'] and any(k in text for k in days_keywords):
                ud['days'] = num
        
        if not ud['budget'] and not ud['days']:
            for num in numbers:
                if num > 1000 and not ud['budget']:
                    ud['budget'] = num
                elif num <= 30 and not ud['days']:
                    ud['days'] = num
        
    # 2. Формируем следующий вопрос
    response = ""
    if not ud['city']:
        response = f"Отлично, вы хотите на {ud['goal'] if ud['goal'] else 'отдых'}! А в каком городе или направлении вы бы хотели отдохнуть? (Например: Сочи, Сухум, Гагра)"
    elif not ud['company']:
        response = "Понял! А с кем вы планируете поездку? (С детьми, второй половинкой, друзьями?)"
    elif not ud['budget']:
        response = f"Отлично, едем в {ud['city']}! На какую сумму вы рассчитываете на одного человека? (Примерно, в рублях)"
    elif not ud['days']:
        response = f"Принято! И на сколько дней планируете поездку в {ud['city']}?"
    else:
        # --- ФИНАЛЬНЫЙ ЭТАП: ПОДБОР ТУРА ---
        response = f"Спасибо! Собираю для вас варианты в **{ud['city']}** на {ud['days']} дней с бюджетом {ud['budget']} руб..."
        st.session_state.messages.append({"role": "assistant", "content": response})
        st.rerun()
        
    st.session_state.messages.append({"role": "assistant", "content": response})
    st.rerun()

# 6. ОТОБРАЖЕНИЕ РЕЗУЛЬТАТОВ ПОДБОРА
ud = st.session_state.user_data
if ud['city'] and ud['company'] and ud['budget'] and ud['days']:
    with st.chat_message("assistant"):
        st.markdown(f"Вот что я нашел для вас в **{ud['city']}**:")
        
        city_hotels = df_hotels[
            (df_hotels['city'].str.lower() == ud['city'].lower()) & 
            (df_hotels['price_rub'] > 1500) 
        ].sort_values('price_rub')
        
        if city_hotels.empty:
            st.markdown(f"К сожалению, в {ud['city']} пока нет подходящих отелей в базе.")
        else:
            city_flights = df_flights[df_flights['to_city'].str.lower() == ud['city'].lower()]
            flight = city_flights.sample(1).iloc[0] if not city_flights.empty else None
            
            city_transfers = df_transfers[df_transfers['city'].str.lower() == ud['city'].lower()]
            transfer = city_transfers.sample(1).iloc[0] if not city_transfers.empty else None
            
            # Считаем полную стоимость и фильтруем
            affordable_hotels = []
            for idx, hotel in city_hotels.iterrows():
                total_price = (hotel['price_rub'] * ud['days']) + (flight['price'] if flight is not None else 0) + (transfer['price'] if transfer is not None else 0)
                if total_price <= ud['budget']:
                    affordable_hotels.append((hotel, total_price))
            
            # Если ничего не подошло
            if not affordable_hotels:
                cheapest_hotel = city_hotels.iloc[0] if not city_hotels.empty else None
                min_price = 0
                if cheapest_hotel is not None:
                    min_price = (cheapest_hotel['price_rub'] * ud['days']) + (flight['price'] if flight is not None else 0) + (transfer['price'] if transfer is not None else 0)
                
                suggested_days = max(1, ud['days'] - 2) 
                
                response = f"Ой! С бюджетом в {ud['budget']} руб. на {ud['days']} дней в {ud['city']} я ничего подходящего не нашел. 😔 Но не расстраивайтесь! Самый близкий вариант стоит от {int(min_price)} руб. за весь тур на {ud['days']} дней. Хотите, я покажу самые близкие варианты (они будут чуть дороже), или, может, сократим количество дней до {suggested_days}?"
                st.markdown(response)
                st.session_state.messages.append({"role": "assistant", "content": response})
                st.session_state.waiting_for_alternative = True
            else:
                # --- НОВАЯ ЛОГИКА: Берем 2 дешевых и 2 дорогих ---
                st.markdown(f"Отлично! Вот варианты, которые вписываются в ваш бюджет {ud['budget']} руб. на {ud['days']} дней:")
                
                # Сортируем по цене
                affordable_hotels.sort(key=lambda x: x[1])
                
                if len(affordable_hotels) <= 4:
                    selected_hotels = affordable_hotels
                else:
                    # Берем 2 самых дешевых и 2 самых дорогих (но в рамках бюджета)
                    selected_hotels = affordable_hotels[:2] + affordable_hotels[-2:]
                
                for hotel, total_price in selected_hotels:
                    pkg = {
                        'hotel': hotel,
                        'flight': flight,
                        'transfer': transfer,
                        'total_price': total_price,
                        'days': ud['days'],
                        'city': ud['city']
                    }
                    
                    with st.container(border=True):
                        col1, col2 = st.columns([2, 1])
                        with col1:
                            stars_text = format_stars(hotel['stars'])
                            st.subheader(f"{hotel['name']} ({stars_text})")
                            st.write(f"**Номер:** {hotel['room_name']}")
                        with col2:
                            st.metric("Итого за тур", f"{int(total_price)} ₽ (за {ud['days']} дн.)")
                            if st.button(f"Забронировать", key=f"book_{hotel.name}"):
                                st.session_state.selected_package = pkg
                                st.rerun() 
            
            # Сбрасываем данные пользователя после показа
            st.session_state.user_data = {k: None for k in st.session_state.user_data}

# Блок для показа альтернатив (если пользователь согласился)
if st.session_state.waiting_for_alternative and ud['city']:
    with st.chat_message("assistant"):
        st.markdown("Вот варианты, которые чуть дороже вашего бюджета, но всё же есть:")
        
        city_hotels = df_hotels[
            (df_hotels['city'].str.lower() == ud['city'].lower()) & 
            (df_hotels['price_rub'] > 1500) 
        ].sort_values('price_rub').head(3)
        
        if city_hotels.empty:
            st.markdown(f"К сожалению, в {ud['city']} пока нет подходящих отелей в базе.")
        else:
            city_flights = df_flights[df_flights['to_city'].str.lower() == ud['city'].lower()]
            flight = city_flights.sample(1).iloc[0] if not city_flights.empty else None
            
            city_transfers = df_transfers[df_transfers['city'].str.lower() == ud['city'].lower()]
            transfer = city_transfers.sample(1).iloc[0] if not city_transfers.empty else None
            
            for idx, hotel in city_hotels.iterrows():
                total_price = (hotel['price_rub'] * ud['days']) + (flight['price'] if flight is not None else 0) + (transfer['price'] if transfer is not None else 0)
                
                pkg = {
                    'hotel': hotel,
                    'flight': flight,
                    'transfer': transfer,
                    'total_price': total_price,
                    'days': ud['days'],
                    'city': ud['city']
                }
                
                with st.container(border=True):
                    col1, col2 = st.columns([2, 1])
                    with col1:
                        stars_text = format_stars(hotel['stars'])
                        st.subheader(f"{hotel['name']} ({stars_text})")
                        st.write(f"**Номер:** {hotel['room_name']}")
                    with col2:
                        st.metric("Итого за тур", f"{int(total_price)} ₽ (за {ud['days']} дн.)")
                        if st.button(f"Забронировать", key=f"book_alt_{hotel.name}"):
                            st.session_state.selected_package = pkg
                            st.rerun() 
        
        st.session_state.waiting_for_alternative = False
        st.session_state.user_data = {k: None for k in st.session_state.user_data}

# 7. ФОРМА БРОНИРОВАНИЯ
if st.session_state.selected_package is not None:
    pkg = st.session_state.selected_package
    
    with st.sidebar:
        st.header("📝 Оформление брони")
        st.write(f"Вы выбрали: **{pkg['hotel']['name']}**")
        
        with st.form("booking_form"):
            name = st.text_input("Ваше имя")
            phone = st.text_input("Ваш телефон (например, +79991234567)")
            email = st.text_input("Ваш email")
            guests = st.number_input("Количество гостей", min_value=1, max_value=10, value=2)
            start_date = st.date_input("Дата заезда", datetime.now() + timedelta(days=1))
            comments = st.text_area("Пожелания")
            
            submitted = st.form_submit_button("Подтвердить и оплатить")
            
            if submitted:
                clean_phone = re.sub(r'\D', '', phone)
                
                if not name or len(clean_phone) < 10:
                    st.error("Заполните имя и введите корректный телефон (минимум 10 цифр)!")
                else:
                    client_id = f"CLIENT-{clean_phone[-4:]}"
                    
                    booking_days = pkg.get('days', 3)
                    booking_city = pkg.get('city', pkg['hotel']['city'])
                    
                    new_booking = {
                        'id_tour': f"TOUR-{random.randint(1000, 9999)}",
                        'id_client': client_id,
                        'reservation_number': f"RES-{random.randint(100000, 999999)}",
                        'person_count': guests,
                        'rooms_number': 1,
                        'guest_number': phone,
                        'guest_email': email,
                        'start_tour_date': str(start_date),
                        'end_tour_date': str(start_date + timedelta(days=booking_days)),
                        'country': '', 
                        'city': booking_city,
                        'activity': 'Отдых',
                        'hotel_type': pkg['hotel']['type'],
                        'hotel_name': pkg['hotel']['name'],
                        'room_type': pkg['hotel']['room_name'],
                        'booking_status': 'Ожидает оплаты',
                        'hotel_number': pkg['hotel']['hotel_number'],
                        'hotel_email': pkg['hotel']['hotel_email'],
                        'payment_status': 'Unpaid',
                        'currency': 'RUB',
                        'comments': comments,
                        'room_code': pkg['hotel']['room_code'],
                        'flight_id': pkg['flight']['flight_id'] if pkg['flight'] is not None else '',
                        'transfer_id': pkg['transfer']['transfer_id'] if pkg['transfer'] is not None else ''
                    }
                   
                    try:
                        print("Новая бронь (демо):", new_booking) 
                        st.success(f"✅ Бронь {new_booking['reservation_number']} успешно создана! (Демо-режим)")
                        st.info(f"Ваш ID клиента: {client_id} (сохранен для будущих покупок)")
                        st.balloons()
                        st.session_state.selected_package = None
                        st.session_state.messages = []
                        st.rerun()
                    except Exception as e:
                        st.error(f"Ошибка при сохранении: {e}")
