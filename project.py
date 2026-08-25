import os
import sys
import sqlite3
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLineEdit, QDialogButtonBox, QApplication, QWidget, QHBoxLayout, \
    QPushButton, QMainWindow, QListWidget, QScrollArea, QLabel, QCheckBox, QListWidgetItem, QMessageBox, QFrame, \
    QFileDialog, QFormLayout, QSpinBox, QTextEdit

DB_PATH = 'recipes.db'
IMAGES_PATH = 'images'
DEFAULT_IMAGE = 'images/no_photo.png'
USERS = 'users.txt'
USER_NAME = 'Unknown'


def save_user(name):
    '''Сохраняет имя в файл'''
    with open(USERS, 'a') as f:
        f.write(name + '\n')


def get_db_connection():
    '''Возвращает подключение к БД'''
    con = sqlite3.connect(DB_PATH)
    con.execute("PRAGMA foreign_keys = ON;")
    return con


class NameDialog(QDialog):
    '''Окно ввода имени при запуске'''
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Ваше имя')
        self.setFixedSize(300, 100)
        self.setStyleSheet('''
        QDialog {
                background-color: #f5deb3}
        
        QLineEdit {border: 1px solid #d2b48c;
                   border-radius: 10px;
                   padding: 5px}
        QPushButton {
                background-color: #d2b48c;
                border-radius: 10px;
                padding: 6px}
        ''')
        layout = QVBoxLayout()
        self.line_edit = QLineEdit()
        self.line_edit.setPlaceholderText("Введите ваше имя")
        layout.addWidget(self.line_edit)
        button = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        button.accepted.connect(self.accept)
        layout.addWidget(button)
        self.setLayout(layout)

    def get_name(self):
        return self.line_edit.text().strip()


def init():
    '''создаёт папки, файлы и таблицы БД при первом запуске'''
    if not os.path.exists(IMAGES_PATH):
        os.makedirs(IMAGES_PATH)
    if not os.path.exists(DEFAULT_IMAGE):
        img = QImage(200, 150, QImage.Format.Format_RGB32)
        img.fill(Qt.GlobalColor.gray)
        img.save(DEFAULT_IMAGE)
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS recipes (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            category TEXT,
            cook_time INTEGER,
            steps TEXT NOT NULL,
            image_path TEXT DEFAULT 'images/no_photo.png'
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS ingredients (
            id INTEGER PRIMARY KEY,
            recipe_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            available INTEGER NOT NULL,
            FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE
            )
        ''')


class RecipeEditor(QDialog):
    '''Окно редактирования или создания нового рецепта'''
    def __init__(self, recipe_id=None):
        super().__init__()
        self.recipe_id = recipe_id
        self.setWindowTitle("Редактор рецепта" if recipe_id else "Новый рецепт")
        self.resize(600, 700)

        self.setStyleSheet('''
                QDialog, QWidget {
                        background-color: #bbfabb}

                QLineEdit {border: 1px solid #86bd86;
                           border-radius: 10px;
                           padding: 5px}
                QPushButton {
                        background-color: #86bd86;
                        border-radius: 10px;
                        padding: 5px}
                
                QTextEdit {
                border: 1px solid #86bd86;
                border-radius: 10px;
                padding: 5px;
                background: white}
                
                QSpinBox {border: 1px solid #86bd86;
                border-radius: 10px;
                padding: 5px}
                
                ''')

        self.title_edit = QLineEdit()
        self.category_edit = QLineEdit()
        self.cook_time_spin = QSpinBox()
        self.cook_time_spin.setRange(0, 14400)
        self.steps_edit = QTextEdit()
        self.image_label = QLabel()
        self.image_label.setFixedSize(200, 150)
        self.image_path = DEFAULT_IMAGE

        self.ingredients_layout = QVBoxLayout()
        self.ingredients = QWidget()
        self.ingredients.setLayout(self.ingredients_layout)

        ading_btn = QPushButton("Добавить ингредиент")
        ading_btn.clicked.connect(self.add_ingredient)

        img_btn = QPushButton("Выбрать изображение")
        img_btn.clicked.connect(self.select_image)

        form = QFormLayout()
        form.addRow("Название:", self.title_edit)
        form.addRow("Категория:", self.category_edit)
        form.addRow("Время приготовления (мин):", self.cook_time_spin)
        form.addRow("Изображение:", img_btn)
        form.addRow(self.image_label)
        form.addRow("Ингредиенты:", ading_btn)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.ingredients)
        scroll.setFixedHeight(200)
        form.addRow(scroll)
        form.addRow("Рецепт (по шагам):", self.steps_edit)

        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.save_recipe)
        button_box.rejected.connect(self.reject)

        recipe_layout = QVBoxLayout()
        recipe_layout.addLayout(form)
        recipe_layout.addWidget(button_box)
        self.setLayout(recipe_layout)

        if recipe_id:
            self.load_recipe()
        self.update_image()

    def select_image(self):
        '''Выбор и сохранение изображения в папку images/'''
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите изображение", "", "Images (*.png *.jpg *.jpeg)"
        )
        try:
            filename = os.path.basename(file_path)
            os.makedirs("images", exist_ok=True)
            save_path = os.path.join("images", filename)
            pixmap = QPixmap(file_path)
            pixmap.save(save_path)
            self.image_path = save_path
            self.update_image()
        except Exception as e:
            QMessageBox(self, "Ошибка", "Невозможно загрузить изображение.")

    def update_image(self):
        '''Обновление изображения в редакторе'''
        pixmap = QPixmap(self.image_path).scaled(200, 150)
        self.image_label.setPixmap(pixmap)

    def add_ingredient(self, name=""):
        '''Добавляет строку для нового ингредиента (поле + кнопка удаления)'''
        frame = QFrame()
        line_edit = QLineEdit()
        line_edit.setText(str(name) if name else "")
        del_btn = QPushButton("✖")
        del_btn.setFixedSize(24, 24)
        del_btn.setStyleSheet("""QPushButton {color: red; border-radius: 12px}""")
        layout = QHBoxLayout()
        layout.addWidget(line_edit)
        layout.addWidget(del_btn)
        frame.setLayout(layout)
        del_btn.clicked.connect(lambda: self.remove_ingredient(frame))
        self.ingredients_layout.addWidget(frame)

    def remove_ingredient(self, frame):
        '''Удаляет строку ингредиента'''
        self.ingredients_layout.removeWidget(frame)
        frame.deleteLater()

    def load_recipe(self):
        '''Загружает данные существующего рецепта'''
        con = get_db_connection()
        cur = con.cursor()
        cur.execute("SELECT title, category, cook_time, steps, image_path FROM recipes WHERE id=?", (self.recipe_id,))
        row = cur.fetchone()
        if row:
            rtitle, category, cook_time, steps, img_path = row
            parts = rtitle.split(" | ", 1)
            name_recipe = parts[0] if len(parts) >= 1 else rtitle
            self.title_edit.setText(name_recipe)
            self.category_edit.setText(category or "")
            self.cook_time_spin.setValue(cook_time or 0)
            self.steps_edit.setPlainText(steps)
            self.image_path = img_path if os.path.exists(img_path) else DEFAULT_IMAGE
            self.update_image()

            cur.execute("SELECT name FROM ingredients WHERE recipe_id=?", (self.recipe_id,))
            for (name,) in cur.fetchall():
                self.add_ingredient(name=name)
        con.close()

    def save_recipe(self):
        '''Сохраняет рецепт и его ингредиенты в базу данных'''
        recipe_name = self.title_edit.text().strip()
        steps = self.steps_edit.toPlainText().strip()
        if not recipe_name:
            QMessageBox.warning(self, "Ошибка", "Укажите название рецепта.")
            return
        if not steps:
            QMessageBox.warning(self, "Ошибка", "Укажите шаги рецепта")
            return

        full_title = f"{recipe_name} | {USER_NAME}"

        ingredient_names = []

        for i in range(self.ingredients_layout.count()):
            item = self.ingredients_layout.itemAt(i)
            if not item or not item.widget():
                continue

            frame = item.widget()
            flayout = frame.layout()
            if flayout and flayout.count() >= 1:
                w = flayout.itemAt(0).widget()

                name = w.text().strip()
                if name:
                    ingredient_names.append(name)

        con = get_db_connection()
        cur = con.cursor()
        try:
            if self.recipe_id is None:
                cur.execute('''
                    INSERT INTO recipes (title, category, cook_time, steps, image_path)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    full_title,
                    self.category_edit.text().strip() or None,
                    self.cook_time_spin.value(),
                    self.steps_edit.toPlainText(),
                    self.image_path
                ))

                recipe_id = cur.lastrowid

            else:
                cur.execute('''
                    UPDATE recipes SET title=?, category=?, cook_time=?, steps=?, image_path=?
                    WHERE id=?
                ''', (
                    full_title,
                    self.category_edit.text().strip() or None,
                    self.cook_time_spin.value(),
                    self.steps_edit.toPlainText(),
                    self.image_path,
                    self.recipe_id
                ))
                recipe_id = self.recipe_id
                cur.execute("DELETE FROM ingredients WHERE recipe_id=?", (recipe_id,))

            for name in ingredient_names:
                cur.execute('''
                    INSERT INTO ingredients (recipe_id, name, available)
                    VALUES (?, ?, 0)
                ''', (recipe_id, name))

            con.commit()
            self.accept()
        except Exception as e:
            con.rollback()
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить рецепт:\n{e}")
        finally:
            con.close()


class MainWindow(QMainWindow):
    '''Главное окно приложения - список рецептов'''
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Книга рецептов")
        self.resize(1000, 700)
        self.setStyleSheet("""
            QMainWindow,QMessageBox {
                background-color: #f5deb3}
                
            QLineEdit, QListWidget, QTextEdit {
                border: 1px solid #d2b48c;
                border-radius: 10px;
                padding: 5px;
                background: white}
                
            QPushButton{
                background-color: #d2b48c;
                border-radius: 10px;
                padding: 6px}
            
            QScrollArea {
                border: none}
                
            QSpinBox {border: 1px solid #d2b48c;
                border-radius: 10px;
                padding: 5px}
            
        """)

        self.search_line = QLineEdit()
        self.search_line.setPlaceholderText("Поиск по названию...")
        self.search_line.textChanged.connect(self.filter_recipes)

        self.list_widget = QListWidget()
        self.list_widget.setFixedWidth(250)
        self.list_widget.itemSelectionChanged.connect(self.show_recipe)

        self.recipe_content = QWidget()
        self.recipe_content.setLayout(QVBoxLayout())
        self.recipe_content.layout()

        self.recipe_scroll = QScrollArea()
        self.recipe_scroll.setWidgetResizable(True)
        self.recipe_scroll.setWidget(self.recipe_content)
        self.recipe_scroll.viewport().setStyleSheet("background: #f5deb3")

        btn_add = QPushButton("Добавить")
        btn_edit = QPushButton("Редактировать")
        btn_delete = QPushButton("Удалить")

        btn_add.clicked.connect(self.add_recipe)
        btn_edit.clicked.connect(self.edit_recipe)
        btn_delete.clicked.connect(self.delete_recipe)

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(btn_add)
        btn_layout.addWidget(btn_edit)
        btn_layout.addWidget(btn_delete)

        nlayout = QHBoxLayout()
        self.btn_prev = QPushButton("←")
        self.btn_next = QPushButton("→")
        self.btn_prev.setFixedSize(40, 30)
        self.btn_next.setFixedSize(40, 30)
        self.btn_prev.clicked.connect(self.navigate_prev)
        self.btn_next.clicked.connect(self.navigate_next)
        nlayout.addStretch()
        nlayout.addWidget(self.btn_prev)
        nlayout.addWidget(self.btn_next)
        nlayout.addStretch()

        left_layout = QVBoxLayout()
        left_layout.addWidget(self.search_line)
        left_layout.addWidget(self.list_widget)
        left_layout.addLayout(btn_layout)
        left_layout.addLayout(nlayout)

        left_widget = QWidget()
        left_widget.setLayout(left_layout)

        main_layout = QHBoxLayout()
        main_layout.addWidget(left_widget)
        main_layout.addWidget(self.recipe_scroll, 1)

        cntn = QWidget()
        cntn.setLayout(main_layout)
        self.setCentralWidget(cntn)

    def load_recipes(self, query=""):
        '''Загружает рецепты в список'''
        self.list_widget.clear()
        con = get_db_connection()
        cur = con.cursor()
        if query:
            cur.execute("SELECT id, title FROM recipes WHERE title LIKE ? ORDER BY title", (f"%{query}%",))
        else:
            cur.execute("SELECT id, title FROM recipes ORDER BY title")
        for r, r_title in cur.fetchall():
            parts = r_title.split(" | ", 1)
            title = parts[0] if len(parts) >= 1 else r_title
            creator = parts[1] if len(parts) == 2 else "Unknown"
            item = QListWidgetItem(f"{title} (создано: {creator})")
            item.setData(Qt.ItemDataRole.UserRole, r)
            self.list_widget.addItem(item)
        con.close()
        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)

    def filter_recipes(self, text):
        '''Фильтрация при вводе в поле поиска'''
        self.load_recipes(text)

    def show_recipe(self):
        '''Отображает выбранный рецепт в правой части окна'''
        curnt = self.list_widget.currentItem()
        if not curnt:
            self.clear_recipe_display()
            return

        recipe_id = curnt.data(Qt.ItemDataRole.UserRole)
        layout = self.recipe_content.layout()
        while layout.count():
            chld = layout.takeAt(0)
            if chld.widget():
                chld.widget().deleteLater()

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT title, category, cook_time, steps, image_path FROM recipes WHERE id=?", (recipe_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            return

        r_title, category, cook_time, steps, img_path = row
        parts = r_title.split(" | ", 1)
        title = parts[0] if len(parts) >= 1 else r_title
        creator = parts[1] if len(parts) == 2 else "Unknown"

        layout.addWidget(QLabel(f"<h2>{title} (создано: {creator})</h2>"))

        if category:
            layout.addWidget(QLabel(f"<b>Категория:</b> {category}"))
        if cook_time:
            layout.addWidget(QLabel(f"<b>Время приготовления:</b> {cook_time} мин"))

        if os.path.exists(img_path):
            img_label = QLabel()
            pixmap = QPixmap(img_path).scaled(300, 250)
            img_label.setPixmap(pixmap)
            layout.addWidget(img_label)
        else:
            layout.addWidget(QLabel("Изображение отсутствует"))

        cur.execute("SELECT id, name, available FROM ingredients WHERE recipe_id=? ORDER BY name", (recipe_id,))
        ingredients = cur.fetchall()
        if ingredients:
            layout.addWidget(QLabel("<h3>Ингредиенты:</h3>"))
            for ing_id, name, avail in ingredients:
                cb = QCheckBox(name)
                cb.setChecked(bool(avail))
                cb.stateChanged.connect(
                    lambda state, rid=recipe_id, iid=ing_id: self.on_ingredient_checked(rid, iid, state)
                )
                layout.addWidget(cb)

        layout.addWidget(QLabel("<h3>Рецепт:</h3>"))
        steps_label = QLabel(steps.replace("\n", "<br>"))
        steps_label.setWordWrap(True)
        steps_label.setStyleSheet("background: white; padding: 10px; border-radius: 10px;")
        layout.addWidget(steps_label)
        layout.addStretch()
        conn.close()

    def clear_recipe_display(self):
        '''Очищает область просмотра рецепта'''
        layout = self.recipe_content.layout()
        while layout.count():
            chld = layout.takeAt(0)
            if chld.widget():
                chld.widget().deleteLater()

    def on_ingredient_checked(self, recipe_id, ingredient_id, status):
        '''Сохраняет состояние (в наличии / нет) в базу данных'''
        available = 1 if status == Qt.CheckState.Checked.value else 0
        con = get_db_connection()
        cur = con.cursor()
        try:
            cur.execute("UPDATE ingredients SET available = ? WHERE id = ?", (available, ingredient_id))
            con.commit()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка\n{e}")
        finally:
            con.close()

    def add_recipe(self):
        '''Открывает редактор для создания нового рецепта'''
        dialog = RecipeEditor()
        if dialog.exec():
            self.load_recipes(self.search_line.text())

    def edit_recipe(self):
        '''Открывает редактор для редактирования выбранного рецепта'''
        current = self.list_widget.currentItem()
        if not current:
            return
        recipe_id = current.data(Qt.ItemDataRole.UserRole)
        dialog = RecipeEditor(recipe_id)
        if dialog.exec():
            self.load_recipes(self.search_line.text())
            self.show_recipe()

    def delete_recipe(self):
        '''Удаляет выбранный рецепт'''
        crrnt = self.list_widget.currentItem()
        if not crrnt:
            return
        recipe_id = crrnt.data(Qt.ItemDataRole.UserRole)
        reply = QMessageBox.question(
            self, "Подтверждение",
            "Удалить рецепт? Это действие нельзя отменить.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            con = get_db_connection()
            cur = con.cursor()
            cur.execute("DELETE FROM recipes WHERE id=?", (recipe_id,))
            con.commit()
            con.close()
            self.load_recipes(self.search_line.text())

    def navigate_prev(self):
        '''Переключение на предыдущий рецепт'''
        count = self.list_widget.count()
        if count == 0:
            return
        current_row = self.list_widget.currentRow()
        if current_row == -1:
            return
        prev_row = (current_row - 1) % count
        self.list_widget.setCurrentRow(prev_row)

    def navigate_next(self):
        '''Переключение на следующий рецепт'''
        count = self.list_widget.count()
        if count == 0:
            return
        current_row = self.list_widget.currentRow()
        if current_row == -1:
            return
        next_row = (current_row + 1) % count
        self.list_widget.setCurrentRow(next_row)


if __name__ == "__main__":
    app = QApplication(sys.argv)

    name_dlg = NameDialog()
    if name_dlg.exec():
        USER_NAME = name_dlg.get_name()

    if USER_NAME == '':
        USER_NAME = 'Unknown'
    save_user(USER_NAME)

    init()

    window = MainWindow()
    window.show()
    window.load_recipes()

    sys.exit(app.exec())
