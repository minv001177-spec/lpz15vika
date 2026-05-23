"""
Библиотечная система с расширенным функционалом
Задания: жанр, даты выдачи/возврата, экспорт CSV, логирование
"""

import json
import os
import csv
from datetime import datetime, date
from typing import List, Dict, Optional, Any


# ==================== ЛОГГЕР ====================

class Logger:
    """Класс для логирования всех действий в системе"""
    
    LOG_FILE = "library.log"
    
    @classmethod
    def log(cls, action: str, details: str = ""):
        """Записывает действие в лог-файл"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {action}: {details}\n"
        
        try:
            with open(cls.LOG_FILE, "a", encoding="utf-8") as f:
                f.write(log_entry)
        except Exception as e:
            print(f"⚠️ Ошибка записи лога: {e}")
    
    @classmethod
    def info(cls, message: str):
        cls.log("INFO", message)
    
    @classmethod
    def error(cls, message: str):
        cls.log("ERROR", message)
    
    @classmethod
    def warning(cls, message: str):
        cls.log("WARNING", message)


# ==================== КЛАССЫ ====================

class Book:
    """Класс, представляющий книгу (с добавлением жанра)"""
    
    def __init__(self, book_id: int, title: str, author: str, year: int, 
                 genre: str = "", copies: int = 1):
        self.book_id = book_id
        self.title = title
        self.author = author
        self.year = year
        self.genre = genre                    # Новое поле: жанр
        self.copies = copies
        self.available = copies
    
    def is_available(self) -> bool:
        """Проверяет, есть ли хотя бы один экземпляр"""
        return self.available > 0
    
    def borrow(self) -> bool:
        """Выдает один экземпляр книги"""
        if self.is_available():
            self.available -= 1
            return True
        return False
    
    def return_book(self) -> bool:
        """Возвращает один экземпляр книги"""
        if self.available < self.copies:
            self.available += 1
            return True
        return False
    
    def to_dict(self) -> dict:
        """Преобразует книгу в словарь для JSON"""
        return {
            "book_id": self.book_id,
            "title": self.title,
            "author": self.author,
            "year": self.year,
            "genre": self.genre,
            "copies": self.copies,
            "available": self.available
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        """Создает книгу из словаря"""
        book = cls(
            data["book_id"],
            data["title"],
            data["author"],
            data["year"],
            data.get("genre", ""),
            data["copies"]
        )
        book.available = data.get("available", data["copies"])
        return book
    
    def __str__(self):
        status = "✓" if self.is_available() else "✗"
        genre_str = f" [{self.genre}]" if self.genre else ""
        return f"[{status}] {self.book_id}: {self.title}{genre_str} — {self.author} ({self.year}) | {self.available}/{self.copies}"


class Person:
    """Базовый класс для человека"""
    
    def __init__(self, name: str, email: str, phone: str):
        self.name = name
        self.email = email
        self.phone = phone
    
    def get_contact_info(self) -> str:
        return f"{self.name} | email: {self.email} | тел: {self.phone}"
    
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "email": self.email,
            "phone": self.phone
        }


class BorrowRecord:
    """Класс для записи о выдаче книги (с датами)"""
    
    def __init__(self, book_id: int, borrow_date: date = None):
        self.book_id = book_id
        self.borrow_date = borrow_date or date.today()
        self.return_date: Optional[date] = None
    
    def return_book(self, return_date: date = None):
        self.return_date = return_date or date.today()
    
    def get_days_borrowed(self) -> int:
        """Возвращает количество дней, сколько книга была на руках"""
        end_date = self.return_date or date.today()
        return (end_date - self.borrow_date).days
    
    def is_active(self) -> bool:
        """Проверяет, находится ли книга на руках"""
        return self.return_date is None
    
    def to_dict(self) -> dict:
        return {
            "book_id": self.book_id,
            "borrow_date": self.borrow_date.isoformat(),
            "return_date": self.return_date.isoformat() if self.return_date else None
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        record = cls(data["book_id"])
        record.borrow_date = date.fromisoformat(data["borrow_date"])
        if data.get("return_date"):
            record.return_date = date.fromisoformat(data["return_date"])
        return record
    
    def __str__(self):
        status = "Активна" if self.is_active() else "Возвращена"
        days = self.get_days_borrowed()
        return f"Книга {self.book_id} | Взята: {self.borrow_date} | {status} | Дней: {days}"


class Reader(Person):
    """Класс читателя (с поддержкой дат)"""
    
    def __init__(self, reader_id: int, name: str, email: str, phone: str):
        super().__init__(name, email, phone)
        self.reader_id = reader_id
        self.borrowed_records: List[BorrowRecord] = []   # Записи о взятых книгах
        self.history: List[str] = []                      # История операций
    
    def borrow_book(self, book_id: int) -> BorrowRecord:
        """Добавляет книгу в список взятых с датой выдачи"""
        record = BorrowRecord(book_id)
        self.borrowed_records.append(record)
        self.history.append(f"Взял книгу {book_id} - {date.today()}")
        Logger.info(f"Читатель {self.name} (ID:{self.reader_id}) взял книгу {book_id}")
        return record
    
    def return_book(self, book_id: int) -> bool:
        """Возвращает книгу с датой возврата"""
        for record in self.borrowed_records:
            if record.book_id == book_id and record.is_active():
                record.return_book()
                days = record.get_days_borrowed()
                self.history.append(f"Вернул книгу {book_id} - {date.today()} (было на руках {days} дн.)")
                Logger.info(f"Читатель {self.name} (ID:{self.reader_id}) вернул книгу {book_id} (дней: {days})")
                return True
        return False
    
    def has_book(self, book_id: int) -> bool:
        """Проверяет, есть ли активная выдача книги у читателя"""
        return any(r.book_id == book_id and r.is_active() for r in self.borrowed_records)
    
    def get_borrowed_count(self) -> int:
        """Количество активных выдач"""
        return sum(1 for r in self.borrowed_records if r.is_active())
    
    def get_active_borrowed_ids(self) -> List[int]:
        """Список ID активных книг"""
        return [r.book_id for r in self.borrowed_records if r.is_active()]
    
    def get_borrow_record(self, book_id: int) -> Optional[BorrowRecord]:
        """Получить запись о выдаче конкретной книги"""
        for record in self.borrowed_records:
            if record.book_id == book_id:
                return record
        return None
    
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["reader_id"] = self.reader_id
        data["borrowed_records"] = [r.to_dict() for r in self.borrowed_records]
        data["history"] = self.history
        return data
    
    @classmethod
    def from_dict(cls, data: dict):
        reader = cls(
            data["reader_id"],
            data["name"],
            data["email"],
            data["phone"]
        )
        reader.borrowed_records = [BorrowRecord.from_dict(r) for r in data.get("borrowed_records", [])]
        reader.history = data.get("history", [])
        return reader
    
    def __str__(self):
        return f"[{self.reader_id}] {self.name} — на руках: {self.get_borrowed_count()} книг"


class Library:
    """Класс, управляющий библиотекой"""
    
    def __init__(self, name: str, books_file: str = "books.json", 
                 readers_file: str = "readers.json"):
        self.name = name
        self.books_file = books_file
        self.readers_file = readers_file
        
        self.books: Dict[int, Book] = {}
        self.readers: Dict[int, Reader] = {}
        
        self._next_book_id = 1
        self._next_reader_id = 1
        
        self._ensure_directories()
        self.load_data()
        Logger.info(f"Библиотека '{name}' инициализирована")
    
    def _ensure_directories(self):
        """Создает необходимые папки"""
        os.makedirs("data", exist_ok=True)
        os.makedirs("reports", exist_ok=True)
    
    # ========== ПОИСК ==========
    
    def find_book_by_id(self, book_id: int) -> Optional[Book]:
        return self.books.get(book_id)
    
    def find_reader_by_id(self, reader_id: int) -> Optional[Reader]:
        return self.readers.get(reader_id)
    
    def search_books(self, query: str) -> List[Book]:
        """Ищет книги по названию, автору или жанру"""
        query = query.lower()
        results = []
        for book in self.books.values():
            if (query in book.title.lower() or 
                query in book.author.lower() or 
                query in book.genre.lower()):
                results.append(book)
        return results
    
    def search_books_by_genre(self, genre: str) -> List[Book]:
        """Поиск книг по жанру (Задание 1)"""
        genre = genre.lower()
        return [book for book in self.books.values() if genre in book.genre.lower()]
    
    def search_readers(self, query: str) -> List[Reader]:
        """Ищет читателей по имени"""
        query = query.lower()
        return [r for r in self.readers.values() if query in r.name.lower()]
    
    # ========== ДОБАВЛЕНИЕ ==========
    
    def add_book(self, title: str, author: str, year: int, 
                 genre: str = "", copies: int = 1) -> Book:
        """Добавляет новую книгу"""
        book = Book(self._next_book_id, title, author, year, genre, copies)
        self.books[self._next_book_id] = book
        self._next_book_id += 1
        self.save_data()
        Logger.info(f"Добавлена книга: '{title}' (ID:{book.book_id}, жанр:{genre or 'не указан'})")
        return book
    
    def add_reader(self, name: str, email: str, phone: str) -> Reader:
        """Добавляет нового читателя"""
        reader = Reader(self._next_reader_id, name, email, phone)
        self.readers[self._next_reader_id] = reader
        self._next_reader_id += 1
        self.save_data()
        Logger.info(f"Добавлен читатель: {name} (ID:{reader.reader_id})")
        return reader
    
    # ========== ВЫДАЧА И ВОЗВРАТ ==========
    
    def borrow_book(self, reader_id: int, book_id: int) -> str:
        """Выдает книгу читателю (с датой выдачи)"""
        reader = self.find_reader_by_id(reader_id)
        if not reader:
            Logger.warning(f"Попытка выдачи книги {book_id} несуществующему читателю {reader_id}")
            return "Читатель не найден"
        
        book = self.find_book_by_id(book_id)
        if not book:
            Logger.warning(f"Попытка выдачи несуществующей книги {book_id}")
            return "Книга не найдена"
        
        if not book.is_available():
            Logger.warning(f"Попытка выдачи недоступной книги '{book.title}' (ID:{book_id})")
            return "Нет доступных экземпляров"
        
        reader.borrow_book(book_id)
        book.borrow()
        self.save_data()
        return f"Книга '{book.title}' выдана {reader.name} (дата: {date.today()})"
    
    def return_book(self, reader_id: int, book_id: int) -> str:
        """Возвращает книгу от читателя (с датой возврата)"""
        reader = self.find_reader_by_id(reader_id)
        if not reader:
            return "Читатель не найден"
        
        book = self.find_book_by_id(book_id)
        if not book:
            return "Книга не найдена"
        
        if not reader.has_book(book_id):
            return "У читателя нет этой книги"
        
        record = reader.get_borrow_record(book_id)
        days = record.get_days_borrowed() if record else 0
        
        reader.return_book(book_id)
        book.return_book()
        self.save_data()
        return f"Книга '{book.title}' возвращена (была на руках {days} дней)"
    
    # ========== ОТЧЕТЫ ==========
    
    def get_all_books(self) -> List[Book]:
        return list(self.books.values())
    
    def get_all_readers(self) -> List[Reader]:
        return list(self.readers.values())
    
    def get_available_books(self) -> List[Book]:
        return [b for b in self.books.values() if b.is_available()]
    
    def get_borrowed_books(self) -> List[dict]:
        """Возвращает список всех активных выдач с датами"""
        borrowed = []
        for reader in self.readers.values():
            for record in reader.borrowed_records:
                if record.is_active():
                    book = self.find_book_by_id(record.book_id)
                    if book:
                        borrowed.append({
                            "reader": reader.name,
                            "reader_id": reader.reader_id,
                            "book": book.title,
                            "book_id": book.book_id,
                            "borrow_date": record.borrow_date,
                            "days_borrowed": record.get_days_borrowed()
                        })
        return borrowed
    
    def get_reader_debtors(self, limit: int = 3) -> List[Reader]:
        """Читатели, у которых больше limit книг на руках"""
        return [r for r in self.readers.values() if r.get_borrowed_count() > limit]
    
    def get_statistics(self) -> dict:
        borrowed_books = self.get_borrowed_books()
        return {
            "total_books": len(self.books),
            "total_readers": len(self.readers),
            "available_books": len(self.get_available_books()),
            "borrowed_books": len(borrowed_books),
            "debtors": len(self.get_reader_debtors()),
            "unique_genres": len(set(b.genre for b in self.books.values() if b.genre))
        }
    
    def get_books_by_genre(self) -> Dict[str, List[Book]]:
        """Группировка книг по жанрам"""
        by_genre = {}
        for book in self.books.values():
            genre = book.genre or "Без жанра"
            if genre not in by_genre:
                by_genre[genre] = []
            by_genre[genre].append(book)
        return by_genre
    
    # ========== ЭКСПОРТ В CSV (Задание 3) ==========
    
    def export_books_to_csv(self, filename: str = None) -> str:
        """Экспорт списка книг в CSV"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"reports/books_export_{timestamp}.csv"
        
        os.makedirs(os.path.dirname(filename) if '/' in filename else 'reports', exist_ok=True)
        
        with open(filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['ID', 'Название', 'Автор', 'Год', 'Жанр', 'Всего экз.', 'Доступно', 'Статус'])
            
            for book in self.books.values():
                writer.writerow([
                    book.book_id,
                    book.title,
                    book.author,
                    book.year,
                    book.genre,
                    book.copies,
                    book.available,
                    'Доступна' if book.is_available() else 'На руках'
                ])
        
        Logger.info(f"Экспорт книг в CSV: {filename}")
        return filename
    
    def export_readers_to_csv(self, filename: str = None) -> str:
        """Экспорт списка читателей в CSV"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"reports/readers_export_{timestamp}.csv"
        
        os.makedirs(os.path.dirname(filename) if '/' in filename else 'reports', exist_ok=True)
        
        with open(filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['ID', 'ФИО', 'Email', 'Телефон', 'Книг на руках', 'История операций'])
            
            for reader in self.readers.values():
                writer.writerow([
                    reader.reader_id,
                    reader.name,
                    reader.email,
                    reader.phone,
                    reader.get_borrowed_count(),
                    '; '.join(reader.history[-5:])  # Последние 5 операций
                ])
        
        Logger.info(f"Экспорт читателей в CSV: {filename}")
        return filename
    
    def export_borrowed_books_to_csv(self, filename: str = None) -> str:
        """Экспорт книг на руках в CSV (с датами)"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"reports/borrowed_export_{timestamp}.csv"
        
        os.makedirs(os.path.dirname(filename) if '/' in filename else 'reports', exist_ok=True)
        
        with open(filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['ID читателя', 'Читатель', 'ID книги', 'Книга', 'Дата выдачи', 'Дней на руках'])
            
            for item in self.get_borrowed_books():
                writer.writerow([
                    item['reader_id'],
                    item['reader'],
                    item['book_id'],
                    item['book'],
                    item['borrow_date'],
                    item['days_borrowed']
                ])
        
        Logger.info(f"Экспорт выданных книг в CSV: {filename}")
        return filename
    
    def export_all_reports(self):
        """Экспортирует все отчеты"""
        books_file = self.export_books_to_csv()
        readers_file = self.export_readers_to_csv()
        borrowed_file = self.export_borrowed_books_to_csv()
        return books_file, readers_file, borrowed_file
    
    # ========== РАБОТА С ФАЙЛАМИ ==========
    
    def save_data(self):
        """Сохраняет данные в JSON файлы"""
        # Сохраняем книги
        books_data = [book.to_dict() for book in self.books.values()]
        with open(f"data/{self.books_file}", 'w', encoding='utf-8') as f:
            json.dump(books_data, f, ensure_ascii=False, indent=4)
        
        # Сохраняем читателей
        readers_data = [reader.to_dict() for reader in self.readers.values()]
        with open(f"data/{self.readers_file}", 'w', encoding='utf-8') as f:
            json.dump(readers_data, f, ensure_ascii=False, indent=4)
    
    def load_data(self):
        """Загружает данные из JSON файлов"""
        books_path = f"data/{self.books_file}"
        readers_path = f"data/{self.readers_file}"
        
        # Загружаем книги
        if os.path.exists(books_path):
            try:
                with open(books_path, 'r', encoding='utf-8') as f:
                    books_data = json.load(f)
                    max_id = 0
                    for data in books_data:
                        book = Book.from_dict(data)
                        self.books[book.book_id] = book
                        max_id = max(max_id, book.book_id)
                    self._next_book_id = max_id + 1
            except Exception as e:
                Logger.error(f"Ошибка загрузки книг: {e}")
        
        # Загружаем читателей
        if os.path.exists(readers_path):
            try:
                with open(readers_path, 'r', encoding='utf-8') as f:
                    readers_data = json.load(f)
                    max_id = 0
                    for data in readers_data:
                        reader = Reader.from_dict(data)
                        self.readers[reader.reader_id] = reader
                        max_id = max(max_id, reader.reader_id)
                    self._next_reader_id = max_id + 1
            except Exception as e:
                Logger.error(f"Ошибка загрузки читателей: {e}")


# ==================== КОНСОЛЬНОЕ ПРИЛОЖЕНИЕ ====================

class LibraryApp:
    """Консольное приложение для управления библиотекой"""
    
    def __init__(self):
        self.lib = Library("Городская библиотека")
        Logger.info("Приложение запущено")
    
    def clear_screen(self):
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def print_header(self, title: str):
        print("\n" + "=" * 60)
        print(f"📚 {title}")
        print("=" * 60)
    
    def print_menu(self):
        print("\n" + "-" * 40)
        print("ГЛАВНОЕ МЕНЮ")
        print("-" * 40)
        print("📖 УПРАВЛЕНИЕ КНИГАМИ:")
        print("   1. Добавить книгу")
        print("   2. Показать все книги")
        print("   3. Поиск книг")
        print("   4. Поиск по жанру 🆕")
        print("   5. Показать доступные книги")
        print("\n👥 УПРАВЛЕНИЕ ЧИТАТЕЛЯМИ:")
        print("   6. Добавить читателя")
        print("   7. Показать всех читателей")
        print("   8. Поиск читателей")
        print("\n🔄 ОПЕРАЦИИ:")
        print("   9. Выдать книгу")
        print("   10. Вернуть книгу")
        print("   11. Книги на руках (с датами) 🆕")
        print("\n📊 ОТЧЕТЫ:")
        print("   12. Статистика")
        print("   13. Должники (>3 книг)")
        print("   14. Книги по жанрам 🆕")
        print("   15. Экспорт отчетов в CSV 🆕")
        print("\n💾 ДРУГОЕ:")
        print("   0. Выход")
        print("-" * 40)
    
    # ========== КНИГИ ==========
    
    def add_book_menu(self):
        self.print_header("ДОБАВЛЕНИЕ КНИГИ")
        
        title = input("Название: ").strip()
        if not title:
            print("❌ Название не может быть пустым")
            return
        
        author = input("Автор: ").strip()
        if not author:
            print("❌ Автор не может быть пустым")
            return
        
        try:
            year = int(input("Год издания: "))
        except ValueError:
            print("❌ Год должен быть числом")
            return
        
        genre = input("Жанр (например: Роман, Детектив, Фантастика): ").strip()
        
        try:
            copies = int(input("Количество экземпляров (по умолчанию 1): ") or "1")
        except ValueError:
            copies = 1
        
        book = self.lib.add_book(title, author, year, genre, copies)
        print(f"\n✅ Книга добавлена: {book}")
    
    def show_books_menu(self):
        self.print_header("ВСЕ КНИГИ")
        books = self.lib.get_all_books()
        
        if not books:
            print("📭 В библиотеке нет книг")
            return
        
        print(f"\n{'ID':<4} {'Статус':<2} {'Название':<30} {'Автор':<20} {'Год':<6} {'Жанр':<15} {'Доступно':<10}")
        print("-" * 95)
        for book in books:
            status = "✓" if book.is_available() else "✗"
            genre = book.genre or "-"
            print(f"{book.book_id:<4} [{status}] {book.title:<30} {book.author:<20} {book.year:<6} {genre:<15} {book.available}/{book.copies}")
    
    def search_books_menu(self):
        self.print_header("ПОИСК КНИГ")
        query = input("Введите название, автора или жанр: ").strip()
        
        if not query:
            print("❌ Введите поисковый запрос")
            return
        
        results = self.lib.search_books(query)
        
        print(f"\n🔍 Найдено книг: {len(results)}")
        for book in results:
            print(book)
    
    def search_by_genre_menu(self):  # Задание 1
        self.print_header("ПОИСК ПО ЖАНРУ")
        genre = input("Введите жанр: ").strip()
        
        if not genre:
            print("❌ Введите жанр")
            return
        
        results = self.lib.search_books_by_genre(genre)
        
        print(f"\n🎭 Книги в жанре '{genre}': {len(results)}")
        for book in results:
            print(book)
    
    def show_available_books_menu(self):
        self.print_header("ДОСТУПНЫЕ КНИГИ")
        books = self.lib.get_available_books()
        
        if not books:
            print("📭 Нет доступных книг")
            return
        
        for book in books:
            print(book)
    
    # ========== ЧИТАТЕЛИ ==========
    
    def add_reader_menu(self):
        self.print_header("ДОБАВЛЕНИЕ ЧИТАТЕЛЯ")
        
        name = input("ФИО: ").strip()
        if not name:
            print("❌ ФИО не может быть пустым")
            return
        
        email = input("Email: ").strip()
        phone = input("Телефон: ").strip()
        
        reader = self.lib.add_reader(name, email, phone)
        print(f"\n✅ Читатель добавлен: {reader}")
    
    def show_readers_menu(self):
        self.print_header("ВСЕ ЧИТАТЕЛИ")
        readers = self.lib.get_all_readers()
        
        if not readers:
            print("👥 Нет читателей")
            return
        
        for reader in readers:
            print(reader)
    
    def search_readers_menu(self):
        self.print_header("ПОИСК ЧИТАТЕЛЕЙ")
        query = input("Введите имя читателя: ").strip()
        
        if not query:
            print("❌ Введите поисковый запрос")
            return
        
        results = self.lib.search_readers(query)
        
        print(f"\n👤 Найдено читателей: {len(results)}")
        for reader in results:
            print(reader)
    
    # ========== ОПЕРАЦИИ ==========
    
    def borrow_book_menu(self):
        self.print_header("ВЫДАЧА КНИГИ")
        
        try:
            reader_id = int(input("ID читателя: "))
            book_id = int(input("ID книги: "))
        except ValueError:
            print("❌ ID должны быть числами")
            return
        
        result = self.lib.borrow_book(reader_id, book_id)
        print(f"\n{result}")
    
    def return_book_menu(self):
        self.print_header("ВОЗВРАТ КНИГИ")
        
        try:
            reader_id = int(input("ID читателя: "))
            book_id = int(input("ID книги: "))
        except ValueError:
            print("❌ ID должны быть числами")
            return
        
        result = self.lib.return_book(reader_id, book_id)
        print(f"\n{result}")
    
    def show_borrowed_books_menu(self):  # Задание 2 - с датами
        self.print_header("КНИГИ НА РУКАХ")
        borrowed = self.lib.get_borrowed_books()
        
        if not borrowed:
            print("📭 Нет книг на руках")
            return
        
        print(f"\n{'Читатель':<25} {'Книга':<30} {'Дата выдачи':<15} {'Дней на руках':<15}")
        print("-" * 85)
        for item in borrowed:
            print(f"{item['reader']:<25} {item['book']:<30} {item['borrow_date']:<15} {item['days_borrowed']:<15}")
    
    # ========== ОТЧЕТЫ ==========
    
    def show_statistics_menu(self):
        self.print_header("СТАТИСТИКА БИБЛИОТЕКИ")
        stats = self.lib.get_statistics()
        
        print(f"📚 Всего книг: {stats['total_books']}")
        print(f"📖 Доступно: {stats['available_books']}")
        print(f"📕 На руках: {stats['borrowed_books']}")
        print(f"👥 Читателей: {stats['total_readers']}")
        print(f"⚠️ Должников (>3 книг): {stats['debtors']}")
        print(f"🏷️ Уникальных жанров: {stats['unique_genres']}")
        
        if stats['total_books'] > 0:
            percent = (stats['available_books'] / stats['total_books']) * 100
            print(f"📊 Доступность книг: {percent:.1f}%")
    
    def show_debtors_menu(self):
        self.print_header("ДОЛЖНИКИ (>3 КНИГ НА РУКАХ)")
        debtors = self.lib.get_reader_debtors()
        
        if not debtors:
            print("✅ Нет должников")
            return
        
        for reader in debtors:
            print(f"⚠️ {reader} — книг на руках: {reader.get_borrowed_count()}")
    
    def show_books_by_genre_menu(self):  # Задание 1
        self.print_header("КНИГИ ПО ЖАНРАМ")
        by_genre = self.lib.get_books_by_genre()
        
        for genre, books in by_genre.items():
            print(f"\n🎭 {genre}:")
            for book in books:
                print(f"   • {book.title} — {book.author} ({book.year}) [доступно: {book.available}/{book.copies}]")
    
    def export_csv_menu(self):  # Задание 3
        self.print_header("ЭКСПОРТ ОТЧЕТОВ В CSV")
        
        print("Выберите тип экспорта:")
        print("   1. Экспорт всех книг")
        print("   2. Экспорт всех читателей")
        print("   3. Экспорт книг на руках")
        print("   4. Экспорт ВСЕХ отчетов")
        
        choice = input("\nВыберите действие (1-4): ").strip()
        
        try:
            if choice == "1":
                filename = self.lib.export_books_to_csv()
                print(f"\n✅ Книги экспортированы: {filename}")
            elif choice == "2":
                filename = self.lib.export_readers_to_csv()
                print(f"\n✅ Читатели экспортированы: {filename}")
            elif choice == "3":
                filename = self.lib.export_borrowed_books_to_csv()
                print(f"\n✅ Книги на руках экспортированы: {filename}")
            elif choice == "4":
                books_file, readers_file, borrowed_file = self.lib.export_all_reports()
                print(f"\n✅ Экспортировано:")
                print(f"   • Книги: {books_file}")
                print(f"   • Читатели: {readers_file}")
                print(f"   • Выданные книги: {borrowed_file}")
            else:
                print("❌ Неверный выбор!")
                return
        except Exception as e:
            print(f"❌ Ошибка экспорта: {e}")
    
    # ========== ГЛАВНЫЙ ЦИКЛ ==========
    
    def run(self):
        self.clear_screen()
        print("=" * 60)
        print("🏫 ДОБРО ПОЖАЛОВАТЬ В БИБЛИОТЕКУ!")
        print(f"   {self.lib.name}")
        print("=" * 60)
        print("\n✨ Новые функции:")
        print("   • Жанры книг")
        print("   • Даты выдачи и возврата")
        print("   • Экспорт отчетов в CSV")
        print("   • Логирование всех действий")
        print("=" * 60)
        
        while True:
            self.print_menu()
            choice = input("\nВыберите действие: ").strip()
            
            if choice == "0":
                print("\n💾 Сохранение данных...")
                self.lib.save_data()
                Logger.info("Приложение закрыто")
                print("👋 До свидания!")
                break
            
            # Книги
            elif choice == "1":
                self.add_book_menu()
            elif choice == "2":
                self.show_books_menu()
            elif choice == "3":
                self.search_books_menu()
            elif choice == "4":
                self.search_by_genre_menu()
            elif choice == "5":
                self.show_available_books_menu()
            
            # Читатели
            elif choice == "6":
                self.add_reader_menu()
            elif choice == "7":
                self.show_readers_menu()
            elif choice == "8":
                self.search_readers_menu()
            
            # Операции
            elif choice == "9":
                self.borrow_book_menu()
            elif choice == "10":
                self.return_book_menu()
            elif choice == "11":
                self.show_borrowed_books_menu()
            
            # Отчеты
            elif choice == "12":
                self.show_statistics_menu()
            elif choice == "13":
                self.show_debtors_menu()
            elif choice == "14":
                self.show_books_by_genre_menu()
            elif choice == "15":
                self.export_csv_menu()
            
            else:
                print("❌ Неверный выбор!")
            
            input("\nНажмите Enter для продолжения...")


# Запуск приложения
if __name__ == "__main__":
    app = LibraryApp()
    app.run()