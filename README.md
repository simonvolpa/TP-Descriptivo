# Argenprop Scraper – CABA

## Descripción

Script en Python que scrapea publicaciones de departamentos en venta desde Argenprop, recorriendo múltiples barrios de CABA y consolidando toda la información en un único dataset estructurado. :contentReference[oaicite:0]{index=0}

---

## Funcionamiento

El scraper:

- Itera sobre una lista de barrios
- Recorre múltiples páginas por barrio
- Extrae datos desde el listado de propiedades
- Accede a cada publicación para obtener información detallada
- Evita duplicados usando control de links
- Genera variables derivadas a partir de texto
- Consolida todos los datos en un único DataFrame
- Exporta el resultado a CSV

---

## Flujo

1. Se define la lista de barrios  
2. Para cada barrio:
   - Se construye la URL base  
   - Se recorren páginas (`max_pages`)  
   - Se extraen propiedades  
3. Para cada propiedad:
   - Se scrapea el listado (precio, dirección, etc.)  
   - Se accede al detalle para completar información  
4. Se generan features derivadas  
5. Se exporta el dataset final  

---

## Datos extraídos

### Desde el listado:
- Precio  
- Expensas  
- Calle  
- Altura  
- Piso  
- Detalles  

### Desde la página de detalle:
- Barrio  
- Tipo de propiedad  
- Dormitorios  
- Baños  
- Ambientes  
- Antigüedad  
- Superficie cubierta (m²)  
- Superficie total (m²)  
- Latitud  
- Longitud  
- Descripción  
- Características  
- Link  

---

## Features derivadas

Se generan variables binarias a partir de texto:

- Amenities  
- Losa central  
- Aire acondicionado  
- Apto crédito  
- Cochera  
- Seguridad  
- Luminoso  
- Balcón aterrazado  
- A estrenar  

---

## Output

- Carpeta: `output/`  
- Formato: CSV separado por `;`  
- Encoding: `utf-8-sig`  

Nombre del archivo:
argenprop_export_ "numero correspondiente"

---

## Uso

Ejecutar el script:

```bash
python scraper.py