# -*- coding: utf-8 -*-
import sys
import time
import requests
from bs4 import BeautifulSoup
from PyQt5 import QtWidgets, QtCore
from Project1 import Ui_MainWindow


# ---------------- SCRAPER THREAD ----------------
class ScraperThread(QtCore.QThread):
    progress = QtCore.pyqtSignal(int)
    product_generated = QtCore.pyqtSignal(list)
    finished = QtCore.pyqtSignal(str)

    def __init__(self, url):
        super().__init__()
        self.url = url
        self.is_paused = False
        self.is_stopped = False

    def run(self):
        try:
            response = requests.get(self.url, timeout=10)
            if response.status_code != 200:
                self.finished.emit(f"Error: {response.status_code} response")
                return

            soup = BeautifulSoup(response.text, "html.parser")
            products = soup.find_all("article", class_="product_pod")
            total = len(products)
            if total == 0:
                self.finished.emit("No products found on page.")
                return

            for i, product in enumerate(products, 1):
                if self.is_stopped:
                    self.finished.emit("Scraping stopped.")
                    return

                while self.is_paused:
                    time.sleep(0.1)

                title = product.h3.a["title"]
                price = product.find("p", class_="price_color").text.strip()
                availability = product.find("p", class_="instock availability").text.strip()
                link = product.h3.a["href"]

                # --- Extract star rating ---
                rating_tag = product.find("p", class_="star-rating")
                rating = rating_tag["class"][1] if rating_tag and len(rating_tag["class"]) > 1 else "No Rating"
                rating_map = {"One": "★☆☆☆☆", "Two": "★★☆☆☆", "Three": "★★★☆☆", "Four": "★★★★☆", "Five": "★★★★★"}
                rating = rating_map.get(rating, rating)

                item = [
                    f"P{i:03d}",
                    title,
                    "Books",
                    price.replace("Â", ""),
                    rating,
                    availability,
                    f"https://books.toscrape.com/{link}"
                ]

                self.product_generated.emit(item)
                self.progress.emit(int((i / total) * 100))
                time.sleep(0.05)

            self.finished.emit("Scraping completed!")

        except Exception as e:
            self.finished.emit(f"Error: {str(e)}")

    def pause(self):
        self.is_paused = True

    def resume(self):
        self.is_paused = False

    def stop(self):
        self.is_stopped = True


# ---------------- MAIN WINDOW ----------------
class ProductDataScraper(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.scraper_thread = None
        self.products = []

        # Connect UI Buttons
        self.ui.btn_start.clicked.connect(self.start_scraping)
        self.ui.btn_pause.clicked.connect(self.pause_scraping)
        self.ui.btn_resume.clicked.connect(self.resume_scraping)
        self.ui.btn_stop.clicked.connect(self.stop_scraping)
        self.ui.btn_sort.clicked.connect(self.sort_data)
        self.ui.btn_search.clicked.connect(self.search_data)
        self.ui.btn_clear.clicked.connect(self.clear_search)
        self.ui.CloseButton.clicked.connect(self.close)
        self.ui.MinimizeButton.clicked.connect(self.showMinimized)

        # Populate combo boxes
        headers = ["Product ID", "Name", "Category", "Brand", "Price", "Rating", "Availability", "URL"]
        self.ui.combo_sortColumn.addItems(headers)
        self.ui.combo_searchColumn.addItems(headers)

        header = self.ui.table_products.horizontalHeader()
        header.setSectionResizeMode(QtWidgets.QHeaderView.Stretch)

    # ---------------- SCRAPING ----------------
    def start_scraping(self):
        url = self.ui.lineEdit_url.text().strip()
        if not url:
            self.ui.label_status.setText("Please enter a URL.")
            return

        self.ui.label_status.setText("Scraping started...")
        self.products.clear()
        self.ui.table_products.setRowCount(0)

        self.scraper_thread = ScraperThread(url)
        self.scraper_thread.product_generated.connect(self.add_row)
        self.scraper_thread.finished.connect(self.on_scraping_finished)
        self.scraper_thread.start()

    def pause_scraping(self):
        if self.scraper_thread:
            self.scraper_thread.pause()
            self.ui.label_status.setText("Scraping paused...")

    def resume_scraping(self):
        if self.scraper_thread:
            self.scraper_thread.resume()
            self.ui.label_status.setText("Scraping resumed...")

    def stop_scraping(self):
        if self.scraper_thread:
            self.scraper_thread.stop()
            self.ui.label_status.setText("Scraping stopped.")

    def on_scraping_finished(self, message):
        self.ui.label_status.setText(message)

    def add_row(self, data):
        self.products.append(data)
        row = self.ui.table_products.rowCount()
        self.ui.table_products.insertRow(row)
        for col, value in enumerate(data):
            self.ui.table_products.setItem(row, col, QtWidgets.QTableWidgetItem(str(value)))

    # ---------------- SORTING ----------------
    def sort_data(self):
        if not self.products:
            self.ui.label_status.setText("No data to sort.")
            return

        col_index = self.ui.combo_sortColumn.currentIndex()
        algo = self.ui.combo_sortAlgo.currentText()

        def key_func(x):
            try:
                return float(str(x[col_index]).replace("£", "").replace("$", "").replace(",", ""))
            except:
                # Convert star rating to numeric for sorting
                stars = {"★☆☆☆☆": 1, "★★☆☆☆": 2, "★★★☆☆": 3, "★★★★☆": 4, "★★★★★": 5}
                return stars.get(x[col_index], str(x[col_index]))

        start_time = time.perf_counter()

        if algo == "Bubble Sort":
            self.bubble_sort(col_index, key_func)
        elif algo == "Selection Sort":
            self.selection_sort(col_index, key_func)
        elif algo == "Insertion Sort":
            self.insertion_sort(col_index, key_func)
        elif algo == "Quick Sort":
            self.products = self.quick_sort(self.products, col_index, key_func)
        elif algo == "Merge Sort":
            self.products = self.merge_sort(self.products, col_index, key_func)
        elif algo == "Counting Sort":
            self.counting_sort(col_index, key_func)
        elif algo == "Radix Sort":
            self.radix_sort(col_index, key_func)
        elif algo == "Bucket Sort":
            self.bucket_sort(col_index, key_func)
        elif algo == "Shell Sort":
            self.shell_sort(col_index, key_func)
        elif algo == "Gnome Sort":
            self.gnome_sort(col_index, key_func)
        else:
            self.products.sort(key=key_func)

        elapsed = round((time.perf_counter() - start_time) * 1000, 3)
        self.display_data()
        self.ui.label_sortTime.setText(f"Time: {elapsed} ms")
        self.ui.label_status.setText(f"Sorted using {algo} in {elapsed} ms")

    def bubble_sort(self, col, key_func):
        n = len(self.products)
        for i in range(n):
            for j in range(0, n - i - 1):
                if key_func(self.products[j]) > key_func(self.products[j + 1]):
                    self.products[j], self.products[j + 1] = self.products[j + 1], self.products[j]

    def selection_sort(self, col, key_func):
        n = len(self.products)
        for i in range(n):
            min_idx = i
            for j in range(i + 1, n):
                if key_func(self.products[j]) < key_func(self.products[min_idx]):
                    min_idx = j
            self.products[i], self.products[min_idx] = self.products[min_idx], self.products[i]

    def insertion_sort(self, col, key_func):
        for i in range(1, len(self.products)):
            key = self.products[i]
            j = i - 1
            while j >= 0 and key_func(self.products[j]) > key_func(key):
                self.products[j + 1] = self.products[j]
                j -= 1
            self.products[j + 1] = key

    def quick_sort(self, arr, col, key_func):
        if len(arr) <= 1:
            return arr
        pivot = arr[len(arr) // 2]
        left = [x for x in arr if key_func(x) < key_func(pivot)]
        middle = [x for x in arr if key_func(x) == key_func(pivot)]
        right = [x for x in arr if key_func(x) > key_func(pivot)]
        return self.quick_sort(left, col, key_func) + middle + self.quick_sort(right, col, key_func)

    def merge_sort(self, arr, col, key_func):
        if len(arr) <= 1:
            return arr
        mid = len(arr) // 2
        left = self.merge_sort(arr[:mid], col, key_func)
        right = self.merge_sort(arr[mid:], col, key_func)
        return self.merge(left, right, col, key_func)

    def merge(self, left, right, col, key_func):
        result = []
        i = j = 0
        while i < len(left) and j < len(right):
            if key_func(left[i]) < key_func(right[j]):
                result.append(left[i])
                i += 1
            else:
                result.append(right[j])
                j += 1
        result.extend(left[i:])
        result.extend(right[j:])
        return result

    # ---------------- EXTRA SORTING ALGORITHMS ----------------
    def counting_sort(self, col, key_func):
        try:
            values = [int(float(key_func(p))) for p in self.products]
        except:
            self.products.sort(key=key_func)
            return

        min_val, max_val = min(values), max(values)
        count = [0] * (max_val - min_val + 1)
        output = [None] * len(values)

        for v in values:
            count[v - min_val] += 1
        for i in range(1, len(count)):
            count[i] += count[i - 1]
        for i in range(len(values) - 1, -1, -1):
            v = values[i]
            output[count[v - min_val] - 1] = self.products[i]
            count[v - min_val] -= 1

        self.products = output

    def radix_sort(self, col, key_func):
        try:
            nums = [int(float(key_func(p))) for p in self.products]
        except:
            self.products.sort(key=key_func)
            return

        max_val = max(nums)
        exp = 1
        arr = self.products.copy()
        while max_val // exp > 0:
            arr = self.counting_sort_for_radix(arr, exp, key_func)
            exp *= 10
        self.products = arr

    def counting_sort_for_radix(self, arr, exp, key_func):
        n = len(arr)
        output = [0] * n
        count = [0] * 10
        nums = [int(float(key_func(p))) for p in arr]

        for num in nums:
            index = (num // exp) % 10
            count[index] += 1
        for i in range(1, 10):
            count[i] += count[i - 1]
        for i in range(n - 1, -1, -1):
            index = (nums[i] // exp) % 10
            output[count[index] - 1] = arr[i]
            count[index] -= 1
        return output

    def bucket_sort(self, col, key_func):
        try:
            nums = [float(key_func(p)) for p in self.products]
        except:
            self.products.sort(key=key_func)
            return

        max_val, min_val = max(nums), min(nums)
        bucket_count = 10
        buckets = [[] for _ in range(bucket_count)]

        for i, num in enumerate(nums):
            index = int((num - min_val) / (max_val - min_val + 1e-9) * (bucket_count - 1))
            buckets[index].append(self.products[i])

        result = []
        for bucket in buckets:
            result.extend(sorted(bucket, key=key_func))
        self.products = result

    def shell_sort(self, col, key_func):
        n = len(self.products)
        gap = n // 2
        while gap > 0:
            for i in range(gap, n):
                temp = self.products[i]
                j = i
                while j >= gap and key_func(self.products[j - gap]) > key_func(temp):
                    self.products[j] = self.products[j - gap]
                    j -= gap
                self.products[j] = temp
            gap //= 2

    def gnome_sort(self, col, key_func):
        i = 0
        while i < len(self.products):
            if i == 0 or key_func(self.products[i]) >= key_func(self.products[i - 1]):
                i += 1
            else:
                self.products[i], self.products[i - 1] = self.products[i - 1], self.products[i]
                i -= 1

    # ---------------- SEARCHING ----------------
    def search_data(self):
        if not self.products:
            self.ui.label_status.setText("No data to search.")
            return
        column = self.ui.combo_searchColumn.currentIndex()
        term = self.ui.lineEdit_searchTerm.text().strip().lower()
        results = [p for p in self.products if term in str(p[column]).lower()]
        self.ui.table_products.setRowCount(0)
        for product in results:
            self.add_row(product)
        self.ui.label_status.setText(f"Search completed ({len(results)} results).")

    def clear_search(self):
        self.display_data()
        self.ui.lineEdit_searchTerm.clear()
        self.ui.label_status.setText("Search cleared.")

    # ---------------- DISPLAY ----------------
    def display_data(self):
        self.ui.table_products.setRowCount(0)
        for product in self.products:
            row = self.ui.table_products.rowCount()
            self.ui.table_products.insertRow(row)
            for col, value in enumerate(product):
                self.ui.table_products.setItem(row, col, QtWidgets.QTableWidgetItem(str(value)))


# ---------------- MAIN ----------------
if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = ProductDataScraper()
    window.show()
    sys.exit(app.exec_())
    #https://books.toscrape.com/
