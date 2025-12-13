# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html


# useful for handling different item types with a single interface
from itemadapter import ItemAdapter
from datetime import datetime


class ScrapyProjectPipeline:
    def process_item(self, item, spider):

        item["timestamp"] = datetime.now().isoformat()

        marketing_tags = item['marketing_tags'] if item['marketing_tags'] else []
        item['marketing_tags'] = []
        for tag in marketing_tags:
            item['marketing_tags'] += [tag.get('title')]

        description_blocks = item['brand']
        item['brand'] = ''
        for desc in description_blocks:
            if desc.get('code') == 'brend':
                values = desc.get('values', [])
                value = values[0].get('name') if values else ''
                item['brand'] = value
                break


        sections = item['section']
        item['section'] = [sections.get('name'), '']
        parent = sections.get('parent')
        while parent and parent is not None:
            item['section'] = [parent.get('name', '')] + item['section']
            parent = parent.get('parent', {})

        sale_tag = ''
        if item['price_data']['original'] is None:
            item['price_data']['original'] = item['price_data']['current']
        if item['price_data']['current'] != item['price_data']['original']:
            sale = int((1 - item['price_data']['current'] / item['price_data']['original']) * 100)
            sale_tag = f'Скидка {sale}%'
        item['price_data']['sale_tag'] = sale_tag

        stock = item['stock']
        item['stock'] = {}
        item['stock']['in_stock'] = item['stock'].get('title', '') == 'Есть в наличии'
        item['stock']['count'] = sum(int(store.get('quantity', '0').split()[0]) for store in item['stock'].get('stores', []))

        metadata = item['metadata']
        item['metadata'] = {
            '__description': '\n'.join([f'{text.get('title', '')}: {text.get('content', '')}' for text in metadata['__description']])
        }
        description_blocks = metadata['KEY']

        for description_block in description_blocks:
            desc_block_key = description_block.get('title', '')
            desc_block_value = ''
            if description_block.get('type', '') == 'select':
                desc_block_value = description_block.get('values')
                desc_block_value = desc_block_value[0].get('name') if desc_block_value else ''
            if description_block.get('type', '') == 'range':
                desc_block_value = description_block.get('max', '')
            item['metadata'][desc_block_key] = desc_block_value


        return item
