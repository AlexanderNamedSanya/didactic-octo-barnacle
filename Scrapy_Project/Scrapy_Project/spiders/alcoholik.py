import scrapy
import math
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule
#https://alkoteka.com/product/vino-tikhoe/belbek-roze-kaberne-sovinon_55714
#https://alkoteka.com/web-api/v1/product/belbek-roze-kaberne-sovinon_55714?city_uuid=4a70f9e0-46ae-11e7-83ff-00155d026416
class AlcoholikSpider(CrawlSpider):
    name = "alcoholik"
    allowed_domains = ["alkoteka.com"]
    # categories = ['vino', 'slaboalkogolnye-napitki-2', 'krepkiy-alkogol']
    categories = ['slaboalkogolnye-napitki-2']
    city_id = '4a70f9e0-46ae-11e7-83ff-00155d026416'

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
        data = response.json().get('results')
        item = {
            'RPC': data.get('vendor_code', 0),
            'url': url,
            'title': data.get('name', ''),
            'marketing_tags': data.get('price_details', []),
            'brand': data.get('description_blocks', {}),
            'section': data.get('category', {}),
            'price_data': {
                'current': data.get('price', 1),
                'original': data.get('prev_price', 1)
            },
            'stock': data.get('availability', []),
            'assets': {
                'main_image': data.get('image_url', ''),
                'set_images': [],
                'view360': [],
                'video': []
            },
            'metadata': {
                '__description': data.get('text_blocks', []),
                'KEY': data.get('description_blocks', [])
            },
            'variants': 1
        }

        yield item