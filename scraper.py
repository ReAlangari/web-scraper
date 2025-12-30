import httpx
from bs4 import BeautifulSoup
import pandas as pd
import re

# Fetch the page
url = "https://sa.aqar.fm/"
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}

response = httpx.get(url, headers=headers)
soup = BeautifulSoup(response.text, 'html.parser')

# Get ALL listing containers
listing_containers = soup.select('#__next > main > div > div._root__Szbd6 > div > div > div._container__Lu67A > div._list__Ka30R > div')

print(f"Found {len(listing_containers)} listing containers")

all_listings = []

for container in listing_containers:
    try:
        # Extract data using relative selectors from container
        data = {}
        
        # Title
        title_elem = container.select_one('div > a > div > div._content__W4gas > div._titleRow__1AWv1 > h4')
        data['title'] = title_elem.get_text(strip=True) if title_elem else ''
        
        # Price - clean up currency symbols
        price_elem = container.select_one('div > a > div > div._content__W4gas > div._price__X51mi > span')
        if price_elem:
            # Remove inner spans
            for span in price_elem.find_all('span'):
                span.decompose()
            price_text = price_elem.get_text(strip=True)
            # Remove currency symbol if present
            price_text = re.sub(r'[^\d,]', '', price_text)
            data['price'] = price_text
        else:
            data['price'] = ''
        
        # Specifications
        specs_container = container.select_one('div > a > div > div._content__W4gas > div._specs__nbsgm')
        if specs_container:
            specs = specs_container.select('div._spec__SIJiK')
            # Clean each spec - remove icons and extra spaces
            clean_specs = []
            for spec in specs[:3]:  # Take only first 3
                for tag in spec.find_all(['span', 'img']):
                    tag.decompose()
                spec_text = spec.get_text(strip=True)
                # Clean up extra spaces
                spec_text = re.sub(r'\s+', ' ', spec_text)
                clean_specs.append(spec_text)
            
            # Ensure we have 3 values
            while len(clean_specs) < 3:
                clean_specs.append('')
            
            data['area'] = clean_specs[0]
            data['bedrooms'] = clean_specs[1]
            data['bathrooms'] = clean_specs[2]
        else:
            data['area'] = data['bedrooms'] = data['bathrooms'] = ''
        
        # Description - clean up newlines and extra spaces
        desc_elem = container.select_one('._description__zVaD6 p')
        if desc_elem:
            description = desc_elem.get_text()
            # Replace multiple newlines with single space
            description = re.sub(r'\n+', ' ', description)
            # Remove extra spaces
            description = re.sub(r'\s+', ' ', description)
            data['description'] = description.strip()
        else:
            data['description'] = ''
        
        # Location
        loc_elem = container.select_one('._footer__CnldH p')
        if loc_elem:
            location = loc_elem.get_text(strip=True)
            # Clean up location format
            location = re.sub(r'\s*-\s*', '-', location)
            data['location'] = location
        else:
            data['location'] = ''
        
        all_listings.append(data)
        print(f"Extracted: {data['title'][:50]}...")
        
    except Exception as e:
        print(f"Error: {e}")
        continue

# Create DataFrame
df = pd.DataFrame(all_listings)

print(f"\nExtracted {len(df)} listings")

# Clean the DataFrame
def clean_dataframe(df):
    """Apply additional cleaning to the DataFrame"""
    
    # Convert price to numeric (for analysis)
    df['price_numeric'] = df['price'].apply(
        lambda x: int(str(x).replace(',', '')) if x and str(x).replace(',', '').isdigit() else 0
    )
    
    # Extract city from location
    df['city'] = df['location'].apply(
        lambda x: x.split('-')[0].strip() if x and '-' in str(x) else ''
    )
    
    # Extract neighborhood from location
    df['neighborhood'] = df['location'].apply(
        lambda x: x.split('-')[1].strip() if x and '-' in str(x) and len(x.split('-')) > 1 else ''
    )
    
    # Extract numeric values from area, bedrooms, bathrooms
    df['area_numeric'] = df['area'].apply(
        lambda x: float(re.findall(r'[\d.]+', str(x))[0]) if x and re.findall(r'[\d.]+', str(x)) else 0
    )
    
    df['bedrooms_numeric'] = df['bedrooms'].apply(
        lambda x: int(re.findall(r'\d+', str(x))[0]) if x and re.findall(r'\d+', str(x)) else 0
    )
    
    df['bathrooms_numeric'] = df['bathrooms'].apply(
        lambda x: int(re.findall(r'\d+', str(x))[0]) if x and re.findall(r'\d+', str(x)) else 0
    )
    
    return df

# Apply cleaning
df = clean_dataframe(df)

print("\nFirst 5 listings:")
print(df[['title', 'price', 'area', 'bedrooms', 'bathrooms', 'city']].head().to_string())

# Save to CSV
df.to_csv('aqar_listings_clean.csv', index=False, encoding='utf-8-sig')
print("\nSaved to aqar_listings_clean.csv")

# Save to Excel (if you have openpyxl)
try:
    df.to_excel('aqar_listings.xlsx', index=False)
    print("Also saved to aqar_listings.xlsx")
except:
    print("Install openpyxl for Excel export: pip install openpyxl")

# Show summary statistics
print("\n" + "="*60)
print("SUMMARY STATISTICS")
print("="*60)

print(f"Total listings: {len(df)}")
print(f"Average price: {df['price_numeric'].mean():,.0f} SAR")
print(f"Highest price: {df['price_numeric'].max():,.0f} SAR")
print(f"Lowest price: {df['price_numeric'].min():,.0f} SAR")

print(f"\nAverage area: {df['area_numeric'].mean():.1f} m²")
print(f"Average bedrooms: {df['bedrooms_numeric'].mean():.1f}")
print(f"Average bathrooms: {df['bathrooms_numeric'].mean():.1f}")

print(f"\nCities distribution:")
for city in df['city'].value_counts().head().items():
    print(f"  {city[0]}: {city[1]} listings")