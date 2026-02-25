#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FunPay Telegram Bot
"""

import requests
from bs4 import BeautifulSoup
import time
import json
import os
import logging
import re
from datetime import datetime

# ===== НАСТРОЙКИ =====
TOKEN = "8718334636:AAHXDzs91BecHEloajckdFVv-B5uZVvntXU"
CHAT_ID = "7672251699"
URL = "https://funpay.com/lots/545/"
CHECK_DELAY = 30

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class FunPayBot:
    def __init__(self):
        self.token = TOKEN
        self.chat_id = CHAT_ID
        self.url = URL
        self.delay = CHECK_DELAY
        self.known_offers = set()
        self.data_file = 'known_offers.json'
        self.first_run = True
        
        self.regions = ['RU']
        self.launchers = ['Лаунчер']
        self.factions = ['Заря', 'Завет', 'Наемники', 'Рубеж', 'Бандиты', 'Сталкеры']
        
        self.faction_emoji = {
            'Заря': '⚡', 'Завет': '📜', 'Наемники': '💀',
            'Рубеж': '🛡️', 'Бандиты': '🔫', 'Сталкеры': '☢️'
        }
        
        self.load_known_offers()
        
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.session = requests.Session()
        
    def send_telegram_message(self, text):
        try:
            url = f"https://api.telegram.org/bot{self.token}/sendMessage"
            data = {
                'chat_id': self.chat_id,
                'text': text,
                'parse_mode': 'HTML',
                'disable_web_page_preview': False
            }
            response = requests.post(url, data=data, timeout=10)
            return response.json() if response.status_code == 200 else None
        except Exception as e:
            logger.error(f"Ошибка отправки: {e}")
            return None
    
    def load_known_offers(self):
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    self.known_offers = set(json.load(f))
                logger.info(f"✅ Загружено {len(self.known_offers)} ID")
                if len(self.known_offers) > 0:
                    self.first_run = False
        except:
            self.known_offers = set()
    
    def save_known_offers(self):
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(list(self.known_offers), f)
        except:
            pass
    
    def get_page(self):
        try:
            response = self.session.get(self.url, headers=self.headers, timeout=15)
            response.encoding = 'utf-8'
            return response.text if response.status_code == 200 else None
        except Exception as e:
            logger.error(f"Ошибка загрузки: {e}")
            return None
    
    def extract_offers(self):
        html = self.get_page()
        if not html:
            return []
        
        soup = BeautifulSoup(html, 'html.parser')
        offers = []
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            if 'offer' in href and 'id=' in href:
                try:
                    id_match = re.search(r'id=(\d+)', href)
                    if not id_match:
                        continue
                    
                    offer_id = id_match.group(1)
                    text = link.get_text(strip=True)
                    
                    if href.startswith('/'):
                        full_url = f"https://funpay.com{href}"
                    else:
                        full_url = href
                    
                    offers.append({
                        'id': offer_id,
                        'url': full_url,
                        'description': text[:200]
                    })
                except:
                    continue
        
        unique = {}
        for offer in offers:
            if offer['id'] not in unique:
                unique[offer['id']] = offer
        
        return list(unique.values())
    
    def check_for_new_offers(self):
        current = self.extract_offers()
        if not current:
            return []
        
        current_ids = {o['id'] for o in current}
        new_ids = current_ids - self.known_offers
        
        if self.first_run and len(self.known_offers) == 0:
            self.known_offers.update(current_ids)
            self.save_known_offers()
            self.first_run = False
            self.send_telegram_message("🤖 Бот запущен на Render.com!")
            return []
        
        if new_ids:
            new = [o for o in current if o['id'] in new_ids]
            self.known_offers.update(new_ids)
            self.save_known_offers()
            return new
        
        return []
    
    def format_message(self, offer):
        return f"🆕 НОВЫЙ ЛОТ!\n\n{offer['description']}\n\n🔗 {offer['url']}"
    
    def run(self):
        print("🤖 Бот запущен")
        check = 0
        while True:
            try:
                check += 1
                logger.info(f"Проверка #{check}")
                
                for offer in self.check_for_new_offers():
                    self.send_telegram_message(self.format_message(offer))
                    time.sleep(2)
                
                time.sleep(self.delay)
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"Ошибка: {e}")
                time.sleep(60)

if __name__ == "__main__":
    FunPayBot().run()