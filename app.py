import pytesseract
import pyautogui
from PIL import Image, ImageEnhance, ImageOps
import csv
from google import genai
import os
import time

API_KEY = "AIzaSyBCaHvHczB_Zs4wDVLeZr5-JEPaTj4BiJo"

client = genai.Client(api_key=API_KEY)

def process_image_for_ocr(img):
    img = img.convert('L')
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(2.0)
    img = ImageOps.invert(img)
    return img

def scrape_steam_sidebar_scrolling(scroll_iterations=20):
    print("Starting scraping process in 5 seconds...")
    time.sleep(5)
    
    sidebar_region = (0, 200, 350, 800)
    raw_names = set()
    
    pyautogui.moveTo(175, 500)
    pyautogui.click()
    time.sleep(0.5)
    
    for i in range(scroll_iterations):
        print(f"Capturing scroll section {i+1}...")
        screenshot = pyautogui.screenshot(region=sidebar_region)
        
        processed_img = process_image_for_ocr(screenshot)
        
        text = pytesseract.image_to_string(processed_img, config='--psm 6')
        
        for line in text.split('\n'):
            if line.strip() and len(line.strip()) > 1:
                raw_names.add(line.strip())
                
        pyautogui.press('down', presses=12, interval=0.05)
        time.sleep(1.5)
        
    print(f"Extracted {len(raw_names)} distinct text fragments from OCR.")
    return "\n".join(raw_names)


def ai_correct_names(messy_text):
    print("Sending text to Gemini API for correction...")
    prompt = f"""
    I have used OCR to scrape a list of video games from my Steam library. 
    The text is messy, contains typos, and might have duplicate fragments. 
    Please identify the actual video game names and return a clean, corrected list.
    Only return the game names, one per line. Do not include standard UI words.
    
    Here is the messy text:
    {messy_text}
    """
    
    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt,
        )
        
        clean_games = response.text.strip().split('\n')
        return [[game.strip()] for game in clean_games if game.strip()]
        
    except Exception as e:
        print(f"API Error Occurred: {e}")
        return []

def save_to_csv(games_list, filename="ai_corrected_games.csv"):
    if not games_list:
        print("The game list is empty. File generation aborted.")
        return
        
    save_path = os.path.abspath(filename)
    
    with open(save_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Corrected Game Name'])
        writer.writerows(games_list)
        
    print(f"SUCCESS: File saved at {save_path}")

if __name__ == "__main__":
    raw_ocr_text = scrape_steam_sidebar_scrolling(scroll_iterations=15)
    
    if raw_ocr_text.strip():
        corrected_data = ai_correct_names(raw_ocr_text)
        save_to_csv(corrected_data)
    else:
        print("ERROR: No text was extracted. The screen coordinates might be wrong.")
