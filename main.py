import sys
import sqlite3
import random
from abc import ABC, abstractmethod

class VaccinationMixin:
    pass

class MedicalHistoryMixin:
    pass

class Person(ABC):
    def __init__(self, user_id: int, full_name: str, phone: str = None):
        self._user_id = user_id
        self.full_name = full_name
        self.__phone = phone

    @property
    def phone(self):
        return self.__phone

    @phone.setter
    def phone(self, value: str):
        if value and len(value) >= 10:
            self.__phone = value
        else:
            raise ValueError("Некорректный формат телефона")

    @abstractmethod
    def show_profile(self) -> str:
        pass

class Owner(Person):
    def show_profile(self) -> str:
        return f"Владелец: {self.full_name}, Тел: {self.phone}"

class Doctor(Person):
    def __init__(self, user_id: int, full_name: str, specialization: str):
        super().__init__(user_id, full_name)
        self.specialization = specialization

    def show_profile(self) -> str:
        return f"Врач: {self.full_name}, Специализация: {self.specialization}"

class Administrator(Person):
    def show_profile(self) -> str:
        return f"Администратор: {self.full_name}"

class Animal(ABC):
    def __init__(self, name: str, age: int):
        self.name = name
        self.age = age

    @abstractmethod
    def make_sound(self) -> str:
        pass

    @abstractmethod
    def show_info(self) -> str:
        pass

class Pet(Animal, VaccinationMixin, MedicalHistoryMixin):
    def __init__(self, pet_id: int, name: str, species: str, age: int, owner_id: int):
        Animal.__init__(self, name, age)
        self.id = pet_id
        self.species = species
        self.owner_id = owner_id

    def make_sound(self) -> str:
        sp = self.species.lower()
        if "кот" in sp or "кош" in sp:
            return "Мяу"
        elif "соб" in sp:
            return "Гав"
        return "Звуки питомца"

    def show_info(self) -> str:
        return f"[{self.id}] {self.species.capitalize()} {self.name}, Возраст: {self.age}"

    def __str__(self) -> str:
        return f"{self.species.capitalize()} {self.name}"

    def __len__(self) -> int:
        return self.age

    def __eq__(self, other) -> bool:
        if not isinstance(other, Pet):
            return False
        return self.name == other.name and self.species == other.species

    def __repr__(self) -> str:
        return f"Pet({self.id}, '{self.name}', '{self.species}', {self.age}, {self.owner_id})"

    @classmethod
    def from_dict(cls, data: dict):
        return cls(data.get("id"), data.get("name"), data.get("species"), data.get("age"), data.get("owner_id"))

    @classmethod
    def from_db_record(cls, row: tuple):
        return cls(row[0], row[1], row[2], row[3], row[4])

class ClinicUtils:
    @staticmethod
    def is_valid_age(age: int) -> bool:
        return 0 <= age <= 30

    @staticmethod
    def generate_medical_card() -> str:
        return f"MC-{random.randint(10000, 99999)}"

class DatabaseManager:
    def __init__(self, db_path="clinic.db"):
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self.init_db()

    def init_db(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS owners (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                phone TEXT
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS doctors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                specialization TEXT
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS pets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                species TEXT,
                age INTEGER,
                owner_id INTEGER,
                FOREIGN KEY (owner_id) REFERENCES owners(id)
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pet_id INTEGER,
                doctor_id INTEGER,
                visit_date TEXT,
                diagnosis TEXT,
                FOREIGN KEY (pet_id) REFERENCES pets(id),
                FOREIGN KEY (doctor_id) REFERENCES doctors(id)
            )
        """)
        self.cursor.execute("""
            CREATE VIEW IF NOT EXISTS clinic_statistics AS
            SELECT 
                p.name AS pet_name,
                o.full_name AS owner_name,
                d.full_name AS doctor_name,
                COUNT(a.id) AS appointments_count,
                a.diagnosis AS last_diagnosis
            FROM pets p
            LEFT JOIN owners o ON p.owner_id = o.id
            LEFT JOIN appointments a ON p.id = a.pet_id
            LEFT JOIN doctors d ON a.doctor_id = d.id
            GROUP BY p.id
        """)
        self.conn.commit()

    def create_owner(self, name, phone):
        self.cursor.execute("INSERT INTO owners (full_name, phone) VALUES (?, ?)", (name, phone))
        self.conn.commit()
        return self.cursor.lastrowid

    def get_owners(self):
        self.cursor.execute("SELECT * FROM owners")
        return self.cursor.fetchall()

    def create_pet(self, name, species, age, owner_id):
        self.cursor.execute("INSERT INTO pets (name, species, age, owner_id) VALUES (?, ?, ?, ?)", (name, species, age, owner_id))
        self.conn.commit()

    def get_pets_by_owner(self, owner_id):
        self.cursor.execute("SELECT * FROM pets WHERE owner_id = ?", (owner_id,))
        return [Pet.from_db_record(row) for row in self.cursor.fetchall()]

    def get_all_pets(self):
        self.cursor.execute("SELECT * FROM pets")
        return [Pet.from_db_record(row) for row in self.cursor.fetchall()]

    def update_pet(self, pet_id, name, species, age):
        self.cursor.execute("UPDATE pets SET name = ?, species = ?, age = ? WHERE id = ?", (name, species, age, pet_id))
        self.conn.commit()

    def delete_pet(self, pet_id):
        self.cursor.execute("DELETE FROM pets WHERE id = ?", (pet_id,))
        self.conn.commit()

    def create_doctor(self, name, spec):
        self.cursor.execute("INSERT INTO doctors (full_name, specialization) VALUES (?, ?)", (name, spec))
        self.conn.commit()

    def get_all_doctors(self):
        self.cursor.execute("SELECT * FROM doctors")
        return self.cursor.fetchall()

    def update_doctor(self, doc_id, name, spec):
        self.cursor.execute("UPDATE doctors SET full_name = ?, specialization = ? WHERE id = ?", (name, spec, doc_id))
        self.conn.commit()

    def delete_doctor(self, doc_id):
        self.cursor.execute("DELETE FROM doctors WHERE id = ?", (doc_id,))
        self.conn.commit()

    def create_appointment(self, pet_id, doc_id, date, diagnosis):
        self.cursor.execute("INSERT INTO appointments (pet_id, doctor_id, visit_date, diagnosis) VALUES (?, ?, ?, ?)", (pet_id, doc_id, date, diagnosis))
        self.conn.commit()

    def get_appointments_by_pet(self, pet_id):
        self.cursor.execute("""
            SELECT a.visit_date, d.full_name, a.diagnosis 
            FROM appointments a
            JOIN doctors d ON a.doctor_id = d.id
            WHERE a.pet_id = ?
        """, (pet_id,))
        return self.cursor.fetchall()

    def get_joined_info(self):
        self.cursor.execute("""
            SELECT p.name, o.full_name, d.full_name, a.visit_date, a.diagnosis
            FROM appointments a
            JOIN pets p ON a.pet_id = p.id
            JOIN owners o ON p.owner_id = o.id
            JOIN doctors d ON a.doctor_id = d.id
        """)
        return self.cursor.fetchall()

    def get_species_stats(self):
        self.cursor.execute("SELECT species, COUNT(*) FROM pets GROUP BY species")
        return self.cursor.fetchall()

    def get_general_stats(self):
        self.cursor.execute("SELECT COUNT(*), AVG(age) FROM pets")
        return self.cursor.fetchone()

    def get_top_doctors(self):
        self.cursor.execute("""
            SELECT full_name FROM doctors WHERE id IN (
                SELECT doctor_id FROM appointments GROUP BY doctor_id HAVING COUNT(id) > (
                    SELECT COUNT(id) * 1.0 / COUNT(DISTINCT doctor_id) FROM appointments
                )
            )
        """)
        return self.cursor.fetchall()

    def get_view_stats(self):
        self.cursor.execute("SELECT * FROM clinic_statistics")
        return self.cursor.fetchall()

    def close(self):
        self.conn.close()

def main_menu():
    db = DatabaseManager()
    while True:
        print("\n--- ВЕТЕРИНАРНАЯ КЛИНИКА ---")
        print("1. Вход как Владелец")
        print("2. Вход как Администратор")
        print("3. Выход")
        choice = input("Выберите роль: ")

        if choice == "1":
            owners = db.get_owners()
            if not owners:
                print("В базе нет владельцев. Создайте профиль.")
                name = input("Имя: ")
                phone = input("Телефон: ")
                try:
                    o = Owner(0, name)
                    o.phone = phone
                    owner_id = db.create_owner(name, phone)
                except ValueError as e:
                    print(e)
                    continue
            else:
                print("\nСписок владельцев:")
                for row in owners:
                    print(f"[{row[0]}] {row[1]}")
                owner_id = int(input("Выберите ID владельца: "))
            
            while True:
                print("\n-- МЕНЮ ВЛАДЕЛЬЦА --")
                print("1. Просмотреть своих питомцев")
                print("2. Записать питомца на прием")
                print("3. Просмотреть историю посещений")
                print("4. Назад")
                sub = input("Действие: ")
                
                if sub == "1":
                    pets = db.get_pets_by_owner(owner_id)
                    for p in pets:
                        print(p.show_info(), f"| Звук: {p.make_sound()}")
                elif sub == "2":
                    pets = db.get_pets_by_owner(owner_id)
                    if not pets:
                        print("У вас нет питомцев.")
                        continue
                    for p in pets:
                        print(p.show_info())
                    p_id = int(input("ID питомца: "))
                    docs = db.get_all_doctors()
                    if not docs:
                        print("Нет доступных врачей.")
                        continue
                    for d in docs:
                        print(f"[{d[0]}] {d[1]} ({d[2]})")
                    d_id = int(input("ID врача: "))
                    date = input("Дата (ГГГГ-ММ-ДД): ")
                    diag = input("Жалобы / Предварительный диагноз: ")
                    db.create_appointment(p_id, d_id, date, diag)
                    print("Запись создана.")
                elif sub == "3":
                    pets = db.get_pets_by_owner(owner_id)
                    for p in pets:
                        print(f"\nИстория для {p.name}:")
                        history = db.get_appointments_by_pet(p.id)
                        for h in history:
                            print(f"Дата: {h[0]}, Врач: {h[1]}, Диагноз: {h[2]}")
                elif sub == "4":
                    break

        elif choice == "2":
            admin = Administrator(1, "Главный Админ")
            print(f"\nПриветствуем, {admin.full_name}")
            while True:
                print("\n-- МЕНЮ АДМИНИСТРАТОРА --")
                print("1. Добавить питомца")
                print("2. Редактировать питомца")
                print("3. Удалить питомца")
                print("4. Управление врачами (CRUD)")
                print("5. Просмотр статистики")
                print("6. Назад")
                sub = input("Действие: ")

                if sub == "1":
                    name = input("Кличка: ")
                    species = input("Вид: ")
                    age = int(input("Возраст: "))
                    if not ClinicUtils.is_valid_age(age):
                        print("Неверный возраст.")
                        continue
                    owners = db.get_owners()
                    for row in owners:
                        print(f"[{row[0]}] {row[1]}")
                    o_id = int(input("ID владельца: "))
                    db.create_pet(name, species, age, o_id)
                    print(f"Создана мед. карта: {ClinicUtils.generate_medical_card()}")
                elif sub == "2":
                    pets = db.get_all_pets()
                    for p in pets:
                        print(p.show_info())
                    p_id = int(input("ID питомца для редактирования: "))
                    name = input("Новая кличка: ")
                    species = input("Новый вид: ")
                    age = int(input("Новый возраст: "))
                    db.update_pet(p_id, name, species, age)
                elif sub == "3":
                    pets = db.get_all_pets()
                    for p in pets:
                        print(p.show_info())
                    p_id = int(input("ID питомца для удаления: "))
                    db.delete_pet(p_id)
                elif sub == "4":
                    print("\n1. Добавить врача\n2. Показать врачей\n3. Редактировать врача\n4. Удалить врача")
                    d_choice = input("Действие: ")
                    if d_choice == "1":
                        d_name = input("ФИО врача: ")
                        spec = input("Специализация: ")
                        db.create_doctor(d_name, spec)
                    elif d_choice == "2":
                        for d in db.get_all_doctors():
                            doc_obj = Doctor(d[0], d[1], d[2])
                            print(doc_obj.show_profile())
                    elif d_choice == "3":
                        for d in db.get_all_doctors():
                            print(f"[{d[0]}] {d[1]}")
                        d_id = int(input("ID врача: "))
                        d_name = input("Новое ФИО: ")
                        spec = input("Новая специализация: ")
                        db.update_doctor(d_id, d_name, spec)
                    elif d_choice == "4":
                        for d in db.get_all_doctors():
                            print(f"[{d[0]}] {d[1]}")
                        d_id = int(input("ID врача: "))
                        db.delete_doctor(d_id)
                elif sub == "5":
                    print("\n--- СТАТИСТИКА ---")
                    g_stats = db.get_general_stats()
                    print(f"Общее кол-во животных: {g_stats[0]}, Средний возраст: {g_stats[1] or 0:.1f}")
                    print("\nЖивотные по видам:")
                    for row in db.get_species_stats():
                        print(f"{row[0]}: {row[1]}")
                    print("\nВрачи с нагрузкой выше среднего:")
                    for row in db.get_top_doctors():
                        print(row[0])
                    print("\nДанные из VIEW (clinic_statistics):")
                    for row in db.get_view_stats():
                        print(f"Питомец: {row[0]}, Владелец: {row[1]}, Врач: {row[2]}, Приемов: {row[3]}, Диагноз: {row[4]}")
                elif sub == "6":
                    break

        elif choice == "3":
            db.close()
            sys.exit()

if __name__ == "__main__":
    main_menu()