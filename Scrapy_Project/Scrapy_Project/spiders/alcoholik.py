import scrapy
import math
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule
#https://alkoteka.com/product/vino-tikhoe/belbek-roze-kaberne-sovinon_55714
#https://alkoteka.com/web-api/v1/product/belbek-roze-kaberne-sovinon_55714?city_uuid=4a70f9e0-46ae-11e7-83ff-00155d026416
class AlcoholikSpider(CrawlSpider):
    name = "alcoholik"
    city_id = '4a70f9e0-46ae-11e7-83ff-00155d026416'
    categories = ['vino']
    allowed_domains = ["alkoteka.com"]
    start_urls = ["https://alkoteka.com/catalog/krepkiy-alkogol"]

    def start_requests(self):
        for category in self.categories:
            page = 1
            url = f'https://alkoteka.com/web-api/v1/product?city_uuid={self.city_id}&page={page}&per_page=20&root_category_slug={category}'
            yield scrapy.Request(url, callback=self.parse_category, cb_kwargs={'category': category, 'page': page})


    def parse_category(self, response, category, page):
        data = response.json()
        for product in data['results']:
            product_url = product['product_url']
            url = f'https://alkoteka.com/web-api/v1/product/{product_url[product_url.rfind('/')+1:]}?city_uuid={self.city_id}'
            yield scrapy.Request(url, callback=self.parse_product, cb_kwargs={'url': product_url})

        next_page = data['meta']['has_more_pages']
        if next_page:
            page += 1
            next_url = f'https://alkoteka.com/web-api/v1/product?city_uuid={self.city_id}&page={page}&per_page=20&root_category_slug={category}'
            yield scrapy.Request(next_url, callback=self.parse_category, cb_kwargs={'category': category, 'page': page})


    def parse_product(self, response, url):
        data = response.json()

        marketing_tags = [label['title'] for label in data['results']['filter_labels'] if label['filter'] == 'dopolnitelno']
        brand = [desc['values'][0]['name'] for desc in data['results']['description_blocks'] if desc['code'] == 'proizvoditel' or desc['code'] == 'brend']
        if len(brand) > 0:
            brand = brand[0]
        section = [data['results']['category']['parent']['name'], data['results']['category']['name']]
        price_original = data['results']['price_details'][0].get('prev_price')
        price_current = data['results']['price_details'][0]['price']
        sale_tag = '0' if price_current == price_original else f'Скидка {int((1 - price_current / price_original) * 100)}%'
        in_stock = True if data['results']['availability']['title'] == 'Есть в наличии' else False
        stock_count = sum(int(store['quantity'].split()[0]) for store in data['results']['availability']['stores'])
        metadata = {
            '__description': '\n'.join([d['content'] for d in data['results']['text_blocks']])
        }
        for desc_block in data['results']['description_blocks']:
            desc_block_key = desc_block['title']
            desc_block_value = ''
            if desc_block['type'] == 'select':
                desc_block_value = desc_block['values'][0]['name']
            elif desc_block['type'] == 'range':
                desc_block_value = desc_block['max']
            metadata[desc_block_key] = desc_block_value

        item = {
            'RPC': str(data['results']['vendor_code']),
            'url': str(url),
            'title': str(data['results']['name']),
            'marketing_tags': marketing_tags,
            'brand': brand,
            'section': section,
            'price_data': {
                'current': float(price_current),
                'original': float(price_original),
                'sale_tag': str(sale_tag)
            },
            'stock': {
                'in_stock': str(in_stock),
                'count': int(stock_count)
            },
            'assets': {
                'main_image': str(data['results']['image_url']),
                'set_images': [],
                'view360': [],
                'video': []
            },
            'metadata': metadata,
            'variants': 1
        }

        yield item