from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
import time
import pandas as pd

driver = webdriver.Chrome()
driver.get("https://www.eloshapes.com/mouse/browse?view=table")
driver.maximize_window()
wait = WebDriverWait(driver, 15)

wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "tr.v-data-table__tr")))

try:
    dropdown = wait.until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "div.v-select__selection"))
    )
    
    driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'center'});", dropdown)
    time.sleep(1)
    
    actions = ActionChains(driver)
    actions.move_to_element(dropdown).click().perform()
    time.sleep(2)

    option_100 = wait.until(
        EC.element_to_be_clickable((By.XPATH, "//div[contains(@class, 'v-list-item__content')]//div[contains(text(), '100')]"))
    )
    driver.execute_script("arguments[0].click();", option_100)
    time.sleep(3)
    print("Changed rows per page to 100 successfully")
except Exception as e:
    print("Rows-per-page dropdown issue:", e)
    
headers = []
try:
    header_elements = driver.find_elements(By.CSS_SELECTOR, 'th.v-data-table__th')
    if len(header_elements) > 2:
        header_elements = header_elements[2:]
    
    headers = [header.text.strip() for header in header_elements if header.text.strip()]
    print(f"Extracted headers (skipped first 2): {headers}")
except Exception as e:
    print(f"Error extracting headers: {e}")
    headers = []

data = []
page = 1
page_limit = 13

while page <= page_limit:
    print(f"Processing page {page}...")
    
    wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "tr.v-data-table__tr")))
    time.sleep(2)
    
    rows = driver.find_elements(By.CSS_SELECTOR, 'tr.v-data-table__tr')
    
    for row in rows:
        try:
            if 'v-data-table__th' in row.get_attribute('class'):
                continue
            all_cols = [td.text.strip() for td in row.find_elements(By.TAG_NAME, 'td')]

            if len(all_cols) > 2:
                cols = all_cols[2:] 
                if cols and any(cols):
                    data.append(cols)
            elif len(all_cols) > 0:
                continue

        except Exception as e:
            print(f"Error processing row: {e}")
    
    try:
        next_selectors = [
            'button.v-pagination__next',
            'li.v-pagination__next button',
            '[aria-label="Next page"]',
            'button[aria-label="Next page"]',
            '.v-pagination .v-pagination__next',
        ]
        
        next_button = None
        for selector in next_selectors:
            try:
                next_button = driver.find_element(By.CSS_SELECTOR, selector)
                if next_button.is_displayed() and next_button.is_enabled():
                    break
            except:
                continue
        
        if not next_button:
            print("Next button not found with any selector")
            break
            
        if 'disabled' in next_button.get_attribute('class') or 'v-pagination__disabled' in next_button.get_attribute('class'):
            print("Next button is disabled - reached last page")
            break
        
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'center'});", next_button)
        time.sleep(1)
    
        try:
            driver.execute_script("arguments[0].click();", next_button)
        except:
            try:
                next_button.click()
            except:
                actions = ActionChains(driver)
                actions.move_to_element(next_button).click().perform()

        time.sleep(3)

        current_url = driver.current_url
        print(f"Navigated to next page, new URL: {current_url}")
        
        page += 1
        
    except Exception as e:
        print(f"Error navigating to next page: {e}")
        print("No more pages to scrape or navigation failed.")
        break

if data:
    df = pd.DataFrame(data)
    df = df.dropna(how='all').dropna(axis=1, how='all')
    
    if headers and len(headers) == len(df.columns):
        df.columns = headers
        print(f"Saved with headers: {headers}")
        name_col = None
        for col in df.columns:
            if 'name' in str(col).lower():
                name_col = col
                break

        if name_col is None:
            name_col = df.columns[0]
    else:
        print("Saving without headers - count mismatch or headers not extracted")
        name_col = 0
        
    print(f"Using name column: {name_col}")
    
    brand_names = df[name_col].astype(str).str.split().str[0].value_counts()
    brand_list = brand_names.index.tolist()
        
    def extract_with_confirmed_brands(name, brands_list):
        name_str = str(name)
        for brand in brands_list:
            if name_str.startswith(brand):
                model = name_str[len(brand):].strip()
                return brand, model
        return 'Unknown', name_str
    
    df[['Brand', 'Model']] = pd.DataFrame(
    df[name_col].astype(str).apply(lambda x: extract_with_confirmed_brands(x, brand_list)).tolist(),
    index=df.index)

    cols = df.columns.tolist()
    cols = [name_col, 'Brand', 'Model'] + [col for col in cols if col not in [name_col, 'Brand', 'Model']]
    df = df[cols]
    
    df.to_csv('eloshapes_mouse_data_v1.csv', index=False)
    print(f"Data saved to eloshapes_mouse_data.csv with {len(data)} rows")
    
    print("Sample of collected data:")
    print(df.head())
else:
    print("No data collected")
driver.quit()