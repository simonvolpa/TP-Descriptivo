import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
import os

all_data_global = []

def clean_text(text):
    if not text:
        return "N/A"
    text = text.replace('\xa0', ' ')
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def parse_address(address_raw):
    calle = altura = piso = "N/A"
    try:
        address_raw = address_raw.replace("Piso ", "").replace("piso ", "")
        match = re.search(r'^(.*?)\s(\d+)(?:,\s?(.*))?$', address_raw)
        if match:
            calle = match.group(1).strip()
            altura = match.group(2).strip()
            piso = match.group(3).strip() if match.group(3) else "0"
        else:
            calle = address_raw
    except:
        pass
    return calle, altura, piso

def extract_number(text):
    if not text:
        return None
    m = re.search(r'\d+', text)
    return int(m.group()) if m else None

def get_detail_data(url, headers):
    data = {
        "Barrio": "N/A",
        "Tipo_Propiedad": "N/A",
        "Dormitorios": None,
        "Banos": None,
        "Ambientes": None,
        "Antiguedad": None,
        "Sup_Cubierta_m2": None,
        "Sup_Total_m2": None,
        "Caracteristicas": "N/A",
        "Latitud": None,
        "Longitud": None,
        "Descripción": "Sin descripción"
    }

    try:
        res = requests.get(url, headers=headers, timeout=10)
        if res.status_code != 200:
            return data

        s = BeautifulSoup(res.content, "html.parser")

        map_div = s.find(attrs={"data-location-map": True}) or s.find(
            attrs={"data-latitude": True, "data-longitude": True}
        )

        if map_div:
            try:
                lat_raw = map_div.get("data-latitude")
                lon_raw = map_div.get("data-longitude")

                if lat_raw:
                    data["Latitud"] = float(lat_raw.replace(",", ".").strip())

                if lon_raw:
                    data["Longitud"] = float(lon_raw.replace(",", ".").strip())
            except:
                pass

        ficha_meta = s.find("input", id="ga-dimension-ficha")
        if ficha_meta:
            sub_barrio = ficha_meta.get("data-sub-barrio")
            barrio = ficha_meta.get("data-barrio")

            if sub_barrio:
                data["Barrio"] = clean_text(sub_barrio)
            elif barrio:
                data["Barrio"] = clean_text(barrio)

        if data["Barrio"] == "N/A":
            title_tag = s.find("h2", class_="titlebar__title")
            if title_tag:
                title_txt = clean_text(title_tag.get_text())
                m = re.search(r"venta en (.+)", title_txt, flags=re.I)
                if m:
                    data["Barrio"] = m.group(1).strip()

        desc = s.find("section", class_="section-description")
        if desc:
            data["Descripción"] = clean_text(
                desc.get_text(" ", strip=True)
            ).replace("Leer más Leer menos", "").strip()

        main_features = s.find("ul", class_="property-main-features")
        if main_features:
            for li in main_features.find_all("li"):
                p = li.find("p", class_="strong")
                txt = clean_text(p.get_text(" ", strip=True)) if p else clean_text(li.get_text(" ", strip=True))
                txt_lower = txt.lower()

                if txt_lower == "departamento":
                    data["Tipo_Propiedad"] = "Departamento"
                elif txt_lower == "casa":
                    data["Tipo_Propiedad"] = "Casa"
                elif txt_lower == "ph":
                    data["Tipo_Propiedad"] = "PH"

                elif "dormitorio" in txt_lower:
                    data["Dormitorios"] = extract_number(txt)

                elif "baño" in txt_lower or "baños" in txt_lower:
                    data["Banos"] = extract_number(txt)

                elif "ambiente" in txt_lower or "ambientes" in txt_lower:
                    data["Ambientes"] = extract_number(txt)

                elif "año" in txt_lower or "años" in txt_lower:
                    data["Antiguedad"] = extract_number(txt)

                elif "cubierta" in txt_lower and data["Sup_Cubierta_m2"] is None:
                    data["Sup_Cubierta_m2"] = extract_number(txt)

        sec_sup = s.find("ul", id="section-superficie")
        if sec_sup:
            for li in sec_sup.find_all("li"):
                txt = clean_text(li.get_text(" ", strip=True)).lower()

                if "sup. cubierta" in txt or "superficie cubierta" in txt:
                    data["Sup_Cubierta_m2"] = extract_number(txt)

                elif "sup. total" in txt or "superficie total" in txt:
                    data["Sup_Total_m2"] = extract_number(txt)

        caracteristicas_textos = []

        for ul in s.find_all("ul"):
            ul_id = ul.get("id", "")
            ul_class = " ".join(ul.get("class", []))
            ul_text = clean_text(ul.get_text(" ", strip=True))

            if (
                "caracter" in ul_id.lower()
                or "caracter" in ul_class.lower()
                or "cant. ambientes" in ul_text.lower()
                or "antiguedad" in ul_text.lower()
                or "apto crédito" in ul_text.lower()
                or "apto credito" in ul_text.lower()
            ):
                caracteristicas_textos.append(ul_text)

                m_ant = re.search(r'antiguedad\s*:?\s*(\d+)', ul_text, flags=re.I)
                if m_ant and data["Antiguedad"] is None:
                    data["Antiguedad"] = int(m_ant.group(1))

                m_amb = re.search(r'cant\.\s*ambientes\s*:?\s*(\d+)', ul_text, flags=re.I)
                if m_amb and data["Ambientes"] is None:
                    data["Ambientes"] = int(m_amb.group(1))

                m_dorm = re.search(r'cant\.\s*dormitorios\s*:?\s*(\d+)', ul_text, flags=re.I)
                if m_dorm and data["Dormitorios"] is None:
                    data["Dormitorios"] = int(m_dorm.group(1))

                m_banos = re.search(r'cant\.\s*baños\s*:?\s*(\d+)', ul_text, flags=re.I)
                if m_banos and data["Banos"] is None:
                    data["Banos"] = int(m_banos.group(1))

        if caracteristicas_textos:
            data["Caracteristicas"] = " | ".join(dict.fromkeys(caracteristicas_textos))

    except:
        pass

    return data

def extract_smart_features(row):
    texto = (
        str(row.get('Descripción', '')) + " " +
        str(row.get('Detalles', '')) + " " +
        str(row.get('Caracteristicas', '')) + " " +
        str(row.get('Antiguedad', ''))
    ).lower()

    return pd.Series({
        "Amenities": 1 if any(x in texto for x in ["amenities", "piscina", "pileta", "sum", "parrilla", "gym", "sauna", "laundry"]) else 0,
        "Losa_Central": 1 if any(x in texto for x in ["losa radiante", "calefacción central", "caldera central", "piso radiante"]) else 0,
        "Aire_Acond": 1 if any(x in texto for x in ["aire acondicionado", "split", " a/c", "frío-calor"]) else 0,
        "Apto_Credito": 1 if ("apto crédito" in texto or "apto credito" in texto) else 0,
        "Cochera": 1 if any(x in texto for x in ["cochera", "espacio guarda coche", "estacionamiento", "guarda coche"]) else 0,
        "Seguridad": 1 if any(x in texto for x in ["vigilancia", "seguridad 24", "tótem", "totem", "encargado"]) else 0,
        "Luminoso": 1 if any(x in texto for x in ["luminoso", "todo luz", "vista abierta", "vista panorámica", "sol"]) else 0,
        "Balcon_Aterrazado": 1 if "aterrazado" in texto or "balcón terraza" in texto else 0,
        "A_Estrenar": 1 if "a estrenar" in texto else 0
    })

def run_scrapper(base_url, max_pages=3):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
    }

    all_data = []
    seen_links = set()
    output_dir = "output"

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    for i in range(1, max_pages + 1):
        url = f"{base_url}?pagina-{i}" if i > 1 else base_url
        print(f"\n--- PROCESANDO PÁGINA {i} ---")
        print(f"URL: {url}")

        try:
            r = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(r.content, 'html.parser')
            items = soup.find_all('div', class_='listing__item')

            if not items:
                break

            for item in items:
                try:
                    link_tag = item.find('a', class_='card')
                    if not link_tag:
                        continue

                    link = "https://www.argenprop.com" + link_tag['href']

                    if link in seen_links:
                        continue
                    seen_links.add(link)

                    price_block = item.find('p', class_='card__price')
                    price_text = clean_text(price_block.text) if price_block else ""
                    p_match = re.search(r'(USD|S)\s?([\d.]+)', price_text)
                    precio = p_match.group(0) if p_match else "Consultar"
                    e_match = re.search(r'\+\s?\$?\s?([\d.]+)', price_text)
                    expensas = e_match.group(0) if e_match else "N/A"

                    address_tag = item.find('p', class_='card__address')
                    raw_address = clean_text(address_tag.text) if address_tag else "N/A"
                    calle, altura, piso = parse_address(raw_address)

                    features_tag = item.find('ul', class_='card__main-features')
                    features = clean_text(features_tag.text) if features_tag else "N/A"

                    print(f"-> Extrayendo: {calle} {altura}...")

                    detail_data = get_detail_data(link, headers)

                    all_data.append({
                        "Precio": precio,
                        "Expensas": expensas,
                        "Calle": calle,
                        "Altura": altura,
                        "Piso": piso,
                        "Detalles": features,
                        "Descripción": detail_data["Descripción"],
                        "Caracteristicas": detail_data["Caracteristicas"],
                        "Barrio": detail_data["Barrio"],
                        "Tipo_Propiedad": detail_data["Tipo_Propiedad"],
                        "Dormitorios": detail_data["Dormitorios"],
                        "Banos": detail_data["Banos"],
                        "Ambientes": detail_data["Ambientes"],
                        "Antiguedad": detail_data["Antiguedad"],
                        "Sup_Cubierta_m2": detail_data["Sup_Cubierta_m2"],
                        "Sup_Total_m2": detail_data["Sup_Total_m2"],
                        "Latitud": detail_data["Latitud"],
                        "Longitud": detail_data["Longitud"],
                        "Link": link
                    })

                    time.sleep(0.3)

                except:
                    continue

        except:
            break

    all_data_global.extend(all_data)

if __name__ == "__main__":
    barrios = [
    "palermo","belgrano","recoleta","caballito","villa-urquiza",
    "almagro","flores","nuñez","puerto-madero","san-telmo",
    "boca","san-nicolas","retiro","parque-patricios",
    "floresta","balvanera","boedo","saavedra",
    "villa-del-parque","constitucion","chacarita"
]

    for barrio in barrios:
        base_url = f"https://www.argenprop.com/departamentos/venta/{barrio}"
        print(f"\n========== BARRIO: {barrio} ==========")
        run_scrapper(base_url, max_pages=50)

    if all_data_global:
        df = pd.DataFrame(all_data_global)
        features_df = df.apply(extract_smart_features, axis=1)
        df = pd.concat([df, features_df], axis=1)

        output_dir = "output"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        filename = f"argenprop_export_{int(time.time())}.csv"
        filepath = os.path.join(output_dir, filename)

        df.to_csv(filepath, sep=';', index=False, encoding='utf-8-sig')
        print(f"\n¡Éxito! Archivo final en: {filepath}")
    else:
        print("No se obtuvieron datos.")