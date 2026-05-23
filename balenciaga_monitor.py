#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Balenciaga Hard Crocs Monitor — GitHub Actions 版
5分ごとに8サイトをチェックしてDiscordに通知する

Discord Webhook URL は GitHub Secret "DISCORD_WEBHOOK_URL" から読み込む
"""

import json, os, sys, time, hashlib, re
from datetime import datetime
from urllib.parse import urlencode, quote

import requests
from bs4 import BeautifulSoup

# ── 設定 ────────────────────────────────────────────────────────
DISCORD_WEBHOOK_URL = os.environ.get(
    'DISCORD_WEBHOOK_URL',
    'https://discord.com/api/webhooks/1507348017852715130/ua48--4GD6ofJn5zOlIBHd0J8cUMBKpMML5eRMXteWWR5-GvAJvMUqj9ABSaZzG-PkAo'
)
TARGET_SIZES   = [39, 40, 41, 42, 43, 44]
SEEN_FILE      = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'seen_items.json')

# ── 検索キーワード ───────────────────────────────────────────────
KEYWORDS_JP = ['バレンシアガ ハードクロックス', 'ハードクロックス', 'balenciaga crocs']
KEYWORDS_EN = ['Balenciaga Hard Crocs', 'Balenciaga Crocs']
ALL_KEYWORDS = KEYWORDS_JP + KEYWORDS_EN

# ── タイトルフィルター ────────────────────────────────────────────
REQUIRED = ['ハードクロックス', 'hard croc', 'hardcroc', 'クロックス', ' crocs', 'crocs ']
EXCLUDED = [
    'バッグ','bag','スニーカー','sneaker','キャップ','cap',
    'tシャツ','t-shirt','パーカー','hoodie','ベルト','belt',
    'ウォレット','wallet','財布','サングラス','glasses',
    'トートバッグ','ショルダー','リュック','ポーチ',
]

def is_relevant(title):
    t = title.lower().replace('　',' ')
    if any(ex.lower() in t for ex in EXCLUDED): return False
    return any(kw.lower() in t for kw in REQUIRED)

# ── サイズ判定 ────────────────────────────────────────────────────
JP_TO_EU = {22:35,23:36,24:38,25:40,26:41,27:43,28:44,29:46,30:47}

def extract_eu_size(text):
    t = text.lower().replace('　',' ')
    m = re.search(r'eu[r]?[\s\-]?(\d{2}(?:\.\d)?)', t)
    if m:
        v = float(m.group(1))
        if 35 <= v <= 50: return int(v)
    m = re.search(r'(?:size|サイズ)[:\s：]?(\d{2}(?:\.\d)?)', t)
    if m:
        v = float(m.group(1))
        if 35 <= v <= 50: return int(v)
        if int(v) in JP_TO_EU: return JP_TO_EU[int(v)]
    m = re.search(r'(\d{2})(?:\.\d)?(?:cm|㎝)', t)
    if m:
        v = int(m.group(1))
        if v in JP_TO_EU: return JP_TO_EU[v]
    m = re.search(r'(?<![/\d])(\d{2})(?![/\d])', t)
    if m:
        v = int(m.group(1))
        if 35 <= v <= 50: return v
    return None

def is_target_size(title, extra=''):
    size = extract_eu_size(title + ' ' + extra)
    return size is None or size in TARGET_SIZES

# ── 状態管理 ──────────────────────────────────────────────────────
def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE,'r',encoding='utf-8') as f: return json.load(f)
    return {}

def save_seen(data):
    with open(SEEN_FILE,'w',encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ── 画像URL正規化 ────────────────────────────────────────────────
def clean_img(url, base=''):
    if not url: return ''
    url = url.strip()
    if url.startswith('//'): return 'https:' + url
    if url.startswith('/'): return base.rstrip('/') + url
    if url.startswith('http'): return url
    return ''

# ── Discord通知 ───────────────────────────────────────────────────
EMOJI  = {'メルカリ':'🛒','ヤフオク':'🔨','ラクマ':'💜','スニーカーダンク':'👟',
          'ZOZOUSED':'👗','カインドオル':'👜','リンカン':'💎','トレファク':'🏪'}
COLOR  = {'メルカリ':0xFF0211,'ヤフオク':0xFF0000,'ラクマ':0x9B59B6,
          'スニーカーダンク':0x1A1A2E,'ZOZOUSED':0x1A1A1A,
          'カインドオル':0xD4A5A5,'リンカン':0x2C3E50,'トレファク':0xE67E22}

def notify(item):
    if not DISCORD_WEBHOOK_URL: return False
    e     = EMOJI.get(item['platform'],'📦')
    color = COLOR.get(item['platform'],0xE8201A)
    price = item.get('price','不明')
    size  = item.get('size','')
    image = item.get('image','')

    desc = [f"## {price}"]
    if size: desc.append(f"📏 サイズ: **{size}**")

    embed = {
        "title":       "🆕 新着出品！",
        "description": "\n".join(desc) + f"\n\n**{item['title'][:120]}**",
        "url":         item['url'],
        "color":       color,
        "fields": [
            {"name": f"{e} 出品サイト", "value": f"**{item['platform']}**", "inline": True},
            {"name": "🔗 リンク",       "value": f"[商品ページを開く]({item['url']})", "inline": True},
        ],
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "footer":    {"text": f"Balenciaga Hard Crocs Monitor 👟  |  {item['platform']}"},
    }
    if image: embed["image"] = {"url": image}

    try:
        r = requests.post(DISCORD_WEBHOOK_URL,
                          json={"username":"Hard Crocs Bot 👟","embeds":[embed]}, timeout=10)
        r.raise_for_status()
        return True
    except Exception as ex:
        print(f"  [Discord エラー] {ex}")
        return False

# ── HTTP ─────────────────────────────────────────────────────────
H = {'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36',
     'Accept-Language':'ja-JP,ja;q=0.9'}

def dedup(items):
    seen, out = set(), []
    for x in items:
        if x['url'] not in seen:
            seen.add(x['url']); out.append(x)
    return out

# ── メルカリ ──────────────────────────────────────────────────────
def search_mercari():
    items = []
    h = {**H,'X-Platform':'web','Accept':'application/json',
         'Origin':'https://jp.mercari.com','Referer':'https://jp.mercari.com/','Content-Type':'application/json'}
    for kw in KEYWORDS_JP + ['Balenciaga Hard Crocs','Balenciaga Crocs']:
        try:
            body = {"pageToken":"","searchCondition":{"keyword":kw,"excludeKeyword":"",
                "sort":"SORT_CREATED_TIME","order":"ORDER_DESC","status":["STATUS_ON_SALE"],
                "categoryId":[],"brandId":[]},
                "defaultDatasets":["DATASET_TYPE_MERCARI","DATASET_TYPE_BEYOND"],
                "indexRouting":"INDEX_ROUTING_UNSPECIFIED","userId":"","pageSize":40,
                "withItemBrand":True,"withItemSize":True}
            r = requests.post('https://api.mercari.jp/v2/entities:search',json=body,headers=h,timeout=20)
            if r.status_code == 200:
                for x in r.json().get('items',[]):
                    iid = x.get('id','')
                    if not iid: continue
                    items.append({'id':f"mercari_{iid}",'title':x.get('name','').strip(),
                        'price':f"¥{x.get('price',0):,}",'url':f"https://jp.mercari.com/item/{iid}",
                        'image':(x.get('thumbnails') or [''])[0],
                        'size':(x.get('itemSize') or {}).get('name',''),'platform':'メルカリ'})
            time.sleep(0.3)
        except Exception as e: print(f"  [メルカリ] {e}")
    return dedup(items)

# ── ヤフオク ──────────────────────────────────────────────────────
def search_yahoo():
    items, seen_urls = [], set()
    import xml.etree.ElementTree as ET
    for kw in ALL_KEYWORDS:
        try:
            url = f'https://auctions.yahoo.co.jp/search/search?p={quote(kw)}&ei=UTF-8&output=rss&s1=new&o1=d&b=1&n=30'
            r = requests.get(url,headers=H,timeout=20)
            if r.status_code != 200: continue
            root = ET.fromstring(r.content)
            ch = root.find('channel')
            if not ch: continue
            for el in ch.findall('item'):
                title = el.findtext('title','').strip()
                link  = el.findtext('link','').strip()
                if not title or not link or link in seen_urls: continue
                seen_urls.add(link)
                desc  = el.findtext('description','')
                pm    = re.search(r'現在価格：([\d,]+)円',desc)
                img_m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']',desc)
                iid   = hashlib.md5(link.encode()).hexdigest()[:16]
                items.append({'id':f"yahoo_{iid}",'title':title,
                    'price':f"¥{pm.group(1)}" if pm else '入札確認',
                    'url':link,'image':img_m.group(1) if img_m else '','platform':'ヤフオク'})
            time.sleep(0.4)
        except Exception as e: print(f"  [ヤフオク] {e}")
    return items

# ── ラクマ ────────────────────────────────────────────────────────
def search_rakuma():
    items, seen_urls = [], set()
    for kw in KEYWORDS_JP:
        try:
            params = urlencode({'query':kw,'sort':'created_at','order':'desc'})
            r = requests.get(f'https://fril.jp/s?{params}',headers=H,timeout=20)
            if r.status_code != 200: continue
            soup = BeautifulSoup(r.text,'html.parser')
            els  = soup.select('.item-box__item') or soup.select('.item-box') or soup.select('article')
            for el in els[:30]:
                title_el = el.select_one('[class*="name"],[class*="title"],h3,h4')
                price_el = el.select_one('[class*="price"]')
                link_el  = el if el.name=='a' else el.select_one('a[href]')
                img_el   = el.select_one('img[src]')
                if not link_el: continue
                href = link_el.get('href','')
                if not href or href in seen_urls: continue
                seen_urls.add(href)
                if not href.startswith('http'): href = 'https://fril.jp'+href
                title = title_el.get_text(strip=True) if title_el else href
                items.append({'id':f"rakuma_{hashlib.md5(href.encode()).hexdigest()[:16]}",
                    'title':title,'price':price_el.get_text(strip=True) if price_el else '不明',
                    'url':href,'image':clean_img(img_el.get('src','') if img_el else '','https://fril.jp'),
                    'platform':'ラクマ'})
            time.sleep(0.4)
        except Exception as e: print(f"  [ラクマ] {e}")
    return items

# ── スニーカーダンク ──────────────────────────────────────────────
def search_snkrdunk():
    items, seen_urls = [], set()
    for kw in ['Balenciaga Hard Crocs','Balenciaga Crocs']:
        try:
            params = urlencode({'keyword':kw,'sort':'new'})
            r = requests.get(f'https://snkrdunk.com/sneakers/search?{params}',headers=H,timeout=20)
            if r.status_code != 200: continue
            soup = BeautifulSoup(r.text,'html.parser')
            els  = soup.select('[class*="ProductCard"]') or soup.select('[class*="product-card"]') or soup.select('article')
            for el in els[:30]:
                title_el = el.select_one('[class*="name"],[class*="Name"],h3')
                price_el = el.select_one('[class*="price"],[class*="Price"]')
                link_el  = el if el.name=='a' else el.select_one('a[href]')
                img_el   = el.select_one('img')
                if not link_el: continue
                href = link_el.get('href','')
                if href and not href.startswith('http'): href='https://snkrdunk.com'+href
                if not href or href in seen_urls: continue
                seen_urls.add(href)
                title = title_el.get_text(strip=True) if title_el else ''
                if not title: continue
                items.append({'id':f"snkrdunk_{hashlib.md5(href.encode()).hexdigest()[:16]}",
                    'title':title,'price':price_el.get_text(strip=True) if price_el else '最安値確認',
                    'url':href,'image':clean_img(img_el.get('src') or img_el.get('data-src','') if img_el else '','https://snkrdunk.com'),
                    'platform':'スニーカーダンク'})
            time.sleep(0.4)
        except Exception as e: print(f"  [スニーカーダンク] {e}")
    return items

# ── ZOZOUSED ──────────────────────────────────────────────────────
def search_zozoused():
    items, seen_urls = [], set()
    for kw in KEYWORDS_JP[:2]:
        try:
            params = urlencode({'query':kw,'sort':'1'})
            r = requests.get(f'https://zozo.jp/search/?{params}',headers=H,timeout=20)
            if r.status_code != 200: continue
            soup = BeautifulSoup(r.text,'html.parser')
            els  = (soup.select('.js-item-detail-link') or soup.select('[class*="goods_item"]') or
                    soup.select('[class*="item-card"]') or soup.select('li[class*="item"]'))
            for el in els[:30]:
                title_el = el.select_one('[class*="name"],[class*="title"],p,h3')
                price_el = el.select_one('[class*="price"]')
                link_el  = el if el.name=='a' else el.select_one('a[href]')
                img_el   = el.select_one('img')
                if not link_el: continue
                href = link_el.get('href','')
                if href and not href.startswith('http'): href='https://zozo.jp'+href
                if not href or href in seen_urls: continue
                seen_urls.add(href)
                title = title_el.get_text(strip=True) if title_el else ''
                if not title: continue
                items.append({'id':f"zozo_{hashlib.md5(href.encode()).hexdigest()[:16]}",
                    'title':title,'price':price_el.get_text(strip=True) if price_el else '不明',
                    'url':href,'image':clean_img(img_el.get('src') or img_el.get('data-src','') if img_el else '','https://zozo.jp'),
                    'platform':'ZOZOUSED'})
            time.sleep(0.4)
        except Exception as e: print(f"  [ZOZOUSED] {e}")
    return items

# ── カインドオル ───────────────────────────────────────────────────
def search_kindal():
    items, seen_urls = [], set()
    for kw in KEYWORDS_JP[:2]+['Balenciaga Hard Crocs','Balenciaga Crocs']:
        try:
            params = urlencode({'q':kw,'sort':'new'})
            r = requests.get(f'https://kindal.com/search?{params}',headers=H,timeout=20)
            if r.status_code != 200: continue
            soup = BeautifulSoup(r.text,'html.parser')
            els  = (soup.select('[class*="ProductCard"]') or soup.select('[class*="product-card"]') or
                    soup.select('[class*="item-card"]') or soup.select('li[class*="product"]') or soup.select('article'))
            for el in els[:30]:
                title_el = el.select_one('[class*="name"],[class*="title"],[class*="Name"],h2,h3,p')
                price_el = el.select_one('[class*="price"],[class*="Price"]')
                link_el  = el if el.name=='a' else el.select_one('a[href]')
                img_el   = el.select_one('img')
                if not link_el: continue
                href = link_el.get('href','')
                if not href: continue
                if not href.startswith('http'): href='https://kindal.com'+href
                if href in seen_urls: continue
                seen_urls.add(href)
                title = title_el.get_text(strip=True) if title_el else ''
                if not title: continue
                items.append({'id':f"kindal_{hashlib.md5(href.encode()).hexdigest()[:16]}",
                    'title':title,'price':price_el.get_text(strip=True) if price_el else '不明',
                    'url':href,'image':clean_img(img_el.get('src') or img_el.get('data-src','') if img_el else '','https://kindal.com'),
                    'platform':'カインドオル'})
            time.sleep(0.4)
        except Exception as e: print(f"  [カインドオル] {e}")
    return items

# ── リンカン ──────────────────────────────────────────────────────
def search_rinkan():
    items, seen_urls = [], set()
    for kw in KEYWORDS_JP[:2]+['Balenciaga Hard Crocs','Balenciaga Crocs']:
        try:
            for url_t in [f'https://www.rinkan.co.jp/search/?q={quote(kw)}&sort=date-desc',
                          f'https://www.rinkan.co.jp/search?keyword={quote(kw)}&order=new']:
                r = requests.get(url_t,headers=H,timeout=20)
                if r.status_code == 200: break
            else: continue
            soup = BeautifulSoup(r.text,'html.parser')
            els  = (soup.select('[class*="item"]') or soup.select('[class*="product"]') or
                    soup.select('[class*="goods"]') or soup.select('li.item') or soup.select('article'))
            for el in els[:30]:
                title_el = el.select_one('[class*="name"],[class*="title"],[class*="brand"],h2,h3,p')
                price_el = el.select_one('[class*="price"]')
                link_el  = el if el.name=='a' else el.select_one('a[href]')
                img_el   = el.select_one('img')
                if not link_el: continue
                href = link_el.get('href','')
                if not href: continue
                if not href.startswith('http'): href='https://www.rinkan.co.jp'+href
                if href in seen_urls: continue
                seen_urls.add(href)
                title = title_el.get_text(strip=True) if title_el else ''
                if not title or len(title)<3: continue
                items.append({'id':f"rinkan_{hashlib.md5(href.encode()).hexdigest()[:16]}",
                    'title':title,'price':price_el.get_text(strip=True) if price_el else '不明',
                    'url':href,'image':clean_img(img_el.get('src') or img_el.get('data-src','') if img_el else '','https://www.rinkan.co.jp'),
                    'platform':'リンカン'})
            time.sleep(0.4)
        except Exception as e: print(f"  [リンカン] {e}")
    return items

# ── トレファク ────────────────────────────────────────────────────
def search_trefac():
    items, seen_urls = [], set()
    for kw in KEYWORDS_JP[:2]+['Balenciaga Hard Crocs','Balenciaga Crocs']:
        try:
            for url_t in [f'https://ec.trefac.jp/search?keyword={quote(kw)}&sort=new',
                          f'https://ec.trefac.jp/products/search?q={quote(kw)}&order=new_arrival']:
                r = requests.get(url_t,headers=H,timeout=20)
                if r.status_code == 200: break
            else: continue
            soup = BeautifulSoup(r.text,'html.parser')
            els  = (soup.select('[class*="product-card"]') or soup.select('[class*="item-card"]') or
                    soup.select('[class*="goods-item"]') or soup.select('li[class*="item"]') or
                    soup.select('[class*="product"]') or soup.select('article'))
            for el in els[:30]:
                title_el = el.select_one('[class*="name"],[class*="title"],[class*="product-name"],h2,h3,p')
                price_el = el.select_one('[class*="price"]')
                link_el  = el if el.name=='a' else el.select_one('a[href]')
                img_el   = el.select_one('img')
                if not link_el: continue
                href = link_el.get('href','')
                if not href: continue
                if not href.startswith('http'): href='https://ec.trefac.jp'+href
                if href in seen_urls: continue
                seen_urls.add(href)
                title = title_el.get_text(strip=True) if title_el else ''
                if not title: continue
                items.append({'id':f"trefac_{hashlib.md5(href.encode()).hexdigest()[:16]}",
                    'title':title,'price':price_el.get_text(strip=True) if price_el else '不明',
                    'url':href,'image':clean_img(img_el.get('src') or img_el.get('data-src','') if img_el else '','https://ec.trefac.jp'),
                    'platform':'トレファク'})
            time.sleep(0.4)
        except Exception as e: print(f"  [トレファク] {e}")
    return items

# ── メイン ────────────────────────────────────────────────────────
SEARCHERS = {
    'メルカリ':         search_mercari,
    'ヤフオク':         search_yahoo,
    'ラクマ':           search_rakuma,
    'スニーカーダンク': search_snkrdunk,
    'ZOZOUSED':         search_zozoused,
    'カインドオル':     search_kindal,
    'リンカン':         search_rinkan,
    'トレファク':       search_trefac,
}

def main():
    seen = load_seen()
    now  = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    line = '━' * 58
    print(f"\n{line}\n🔍 チェック開始 | {now}\n対象サイズ: EU {TARGET_SIZES}\n{line}")

    all_items = []
    for name, func in SEARCHERS.items():
        print(f"[{name}] 検索中...", end=' ', flush=True)
        found = func()
        print(f"{len(found)}件")
        all_items.extend(found)

    # タイトルフィルター
    before     = len(all_items)
    all_items  = [x for x in all_items if is_relevant(x['title'])]
    print(f"\n合計 {before}件 → フィルター後 {len(all_items)}件")

    new_count = 0
    for item in all_items:
        iid    = item['id']
        is_new = iid not in seen
        size_ok = is_target_size(item['title'], item.get('size',''))

        if is_new and size_ok:
            print(f"\n🆕 新着: [{item['platform']}] {item['title'][:60]}")
            print(f"   価格: {item.get('price','不明')}  画像: {'あり' if item.get('image') else 'なし'}")
            ok = notify(item)
            print(f"   Discord: {'✅ 送信' if ok else '⚠️ 失敗'}")
            new_count += 1

        seen[iid] = {
            'title':    item['title'][:80],
            'platform': item['platform'],
            'found_at': datetime.now().isoformat(),
            'notified': is_new and size_ok,
        }

    save_seen(seen)
    print(f"\n完了: 新着通知 {new_count}件 | 累計 {len(seen)}件\n{line}\n")

if __name__ == '__main__':
    main()
