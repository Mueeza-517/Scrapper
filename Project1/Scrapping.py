"""
Scraper Worker Module
Contains the QThread-based web scraper for OpenFoodFacts
"""

import time
import traceback
from PyQt5.QtCore import QThread, pyqtSignal
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ==================== SCRAPER WORKER THREAD ====================

class ScraperWorker(QThread):
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    data_chunk = pyqtSignal(list)  # Emit individual product data
    finished = pyqtSignal(list)
    error = pyqtSignal(str)
    
    def __init__(self, max_pages=500, chromedriver_path=r"C:\Program Files\chromedriver-win64\chromedriver.exe"):
        super().__init__()
        self.max_pages = max_pages
        self.chromedriver_path = chromedriver_path
        self.is_running = True
        self.is_paused = False
        self.data = []
        
    def run(self):
        try:
            self.status.emit("🔧 Initializing Chrome WebDriver...")
            chrome_options = Options()
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            
            try:
                service = Service(self.chromedriver_path)
                driver = webdriver.Chrome(service=service, options=chrome_options)
            except:
                # Fallback if path is incorrect
                driver = webdriver.Chrome(options=chrome_options)
            
            driver.set_page_load_timeout(30)
            total_products = 0
            total_expected = 0  # Will calculate after first page
            
            for page_num in range(1, self.max_pages + 1):
                if not self.is_running:
                    self.status.emit("🛑 Scraping stopped by user")
                    break
                    
                while self.is_paused:
                    time.sleep(0.1)
                    if not self.is_running:
                        break
                
                # Correct pagination URL - OpenFoodFacts uses /page/X format
                page_url = f"https://world.openfoodfacts.org/{page_num}"
                
                self.status.emit(f"📄 Loading page {page_num}/{self.max_pages}...")
                
                try:
                    driver.get(page_url)
                    time.sleep(2)  # Allow page to fully render
                    
                    # Wait for product links to appear (max 20 seconds)
                    try:
                        product_links_elements = WebDriverWait(driver, 20).until(
                            EC.presence_of_all_elements_located((By.XPATH, "//a[contains(@href,'/product/')]"))
                        )
                    except Exception:
                        self.status.emit(f"⚠️ Timeout on page {page_num}, skipping...")
                        continue
                    
                    # Extract all unique product URLs from this page
                    product_links = []
                    seen_links = set()
                    for pl in product_links_elements:
                        href = pl.get_attribute("href")
                        if href and "/product/" in href and "openfoodfacts.org/product/" in href and href not in seen_links:
                            product_links.append(href)
                            seen_links.add(href)
                    
                    if not product_links:
                        self.status.emit(f"⚠️ No products found on page {page_num}, stopping...")
                        break
                    
                    self.status.emit(f"✅ Found {len(product_links)} products on page {page_num}")
                    
                    # Calculate total expected products after first page
                    if page_num == 1:
                        total_expected = len(product_links) * self.max_pages
                    
                    # Scrape each product on this page
                    for idx, link in enumerate(product_links, 1):
                        if not self.is_running:
                            break
                            
                        while self.is_paused:
                            time.sleep(0.1)
                            if not self.is_running:
                                break
                        
                        try:
                            driver.get(link)
                            
                            # Wait for product page to load
                            try:
                                WebDriverWait(driver, 10).until(
                                    EC.presence_of_element_located((By.CSS_SELECTOR, "h2.title-1[itemprop='name']"))
                                )
                            except:
                                # If product page doesn't load properly, skip it
                                self.status.emit(f"⚠️ Failed to load product {idx}/{len(product_links)} on page {page_num}")
                                continue
                            
                            # Extract product data
                            try:
                                name = driver.find_element(By.CSS_SELECTOR, "h2.title-1[itemprop='name']").text
                            except:
                                name = "N/A"
                            
                            try:
                                barcode = driver.find_element(By.CSS_SELECTOR, "span#barcode[property='food:code']").text
                            except:
                                barcode = "N/A"
                            
                            try:
                                quantity = driver.find_element(By.CSS_SELECTOR, "span#field_quantity_value").text
                            except:
                                quantity = "N/A"
                            
                            try:
                                packaging = driver.find_element(By.CSS_SELECTOR, "span#field_packaging_value").text
                            except:
                                packaging = "N/A"
                            
                            try:
                                brand = driver.find_element(By.CSS_SELECTOR, "span#field_brands_value").text
                            except:
                                brand = "N/A"
                            
                            try:
                                category = driver.find_element(By.CSS_SELECTOR, "span#field_categories_value").text
                            except:
                                category = "N/A"
                            
                            try:
                                store = driver.find_element(By.CSS_SELECTOR, "span#field_stores_value").text
                            except:
                                store = "N/A"
                            
                            try:
                                country = driver.find_element(By.CSS_SELECTOR, "span#field_countries_value").text
                            except:
                                country = "N/A"
                            
                            product_data = [name, barcode, quantity, packaging, brand, category, store, country]
                            self.data.append(product_data)
                            total_products += 1
                            
                            # Emit each product as it's scraped
                            self.data_chunk.emit(product_data)
                            
                            # Calculate progress
                            if total_expected > 0:
                                progress_val = int((total_products / total_expected) * 100)
                            else:
                                progress_val = int((page_num / self.max_pages) * 100)
                            
                            self.progress.emit(min(progress_val, 100))
                            self.status.emit(f"✅ Page {page_num}/{self.max_pages} - Product {idx}/{len(product_links)} - Total: {total_products}")
                            
                        except Exception as product_error:
                            self.status.emit(f"⚠️ Error on product {idx}: {str(product_error)[:50]}")
                            continue
                    
                    self.status.emit(f"✅ Completed page {page_num}/{self.max_pages} - {total_products} total products")
                    
                except Exception as page_error:
                    self.status.emit(f"❌ Error on page {page_num}: {str(page_error)[:100]}")
                    # Continue to next page instead of stopping
                    continue
            
            driver.quit()
            self.progress.emit(100)
            self.status.emit(f"🎉 Scraping completed! Total: {len(self.data)} products from {page_num} pages")
            self.finished.emit(self.data)
            
        except Exception as e:
            self.error.emit(f"❌ Scraping error:\n{str(e)}\n{traceback.format_exc()}")
            try:
                driver.quit()
            except:
                pass
    
    def pause(self):
        self.is_paused = True
        
    def resume(self):
        self.is_paused = False
        
    def stop(self):
        self.is_running = False
        self.is_paused = False