from django.core.management.base import BaseCommand
from django.utils.text import slugify
from store.models import Category, Product


class Command(BaseCommand):
    help = 'Create initial categories and sample products'

    def handle(self, *args, **options):
        # Create categories
        categories_data = [
            {'name': 'Cricket Bats', 'slug': 'cricket-bats'},
            {'name': 'Cricket Balls', 'slug': 'cricket-balls'},
            {'name': 'Protective Gear', 'slug': 'protective-gear'},
            {'name': 'Clothing', 'slug': 'clothing'},
            {'name': 'Footwear', 'slug': 'footwear'},
            {'name': 'Accessories', 'slug': 'accessories'},
        ]

        created_categories = []
        for cat_data in categories_data:
            category, created = Category.objects.get_or_create(
                name=cat_data['name'],
                defaults={
                    'slug': cat_data['slug']
                }
            )
            if created:
                created_categories.append(category)
                self.stdout.write(self.style.SUCCESS(f'Created category: {category.name}'))
            else:
                self.stdout.write(self.style.WARNING(f'Category already exists: {category.name}'))

        # Create sample products
        products_data = [
            # Cricket Bats
            {'name': 'Professional Willow Bat', 'category': 'Cricket Bats', 'price': 12999.00, 'stock': 10, 'featured': True},
            {'name': 'Kashmir Willow Bat', 'category': 'Cricket Bats', 'price': 3499.00, 'stock': 15, 'featured': False},
            {'name': 'Junior Cricket Bat', 'category': 'Cricket Bats', 'price': 1499.00, 'stock': 20, 'featured': False},
            
            # Cricket Balls
            {'name': 'Leather Cricket Ball', 'category': 'Cricket Balls', 'price': 699.00, 'stock': 50, 'featured': True},
            {'name': 'Tennis Cricket Ball', 'category': 'Cricket Balls', 'price': 149.00, 'stock': 100, 'featured': False},
            {'name': 'Practice Cricket Ball', 'category': 'Cricket Balls', 'price': 399.00, 'stock': 75, 'featured': False},
            
            # Protective Gear
            {'name': 'Cricket Helmet', 'category': 'Protective Gear', 'price': 2499.00, 'stock': 25, 'featured': True},
            {'name': 'Batting Pads', 'category': 'Protective Gear', 'price': 2999.00, 'stock': 20, 'featured': False},
            {'name': 'Wicket Keeping Gloves', 'category': 'Protective Gear', 'price': 1999.00, 'stock': 15, 'featured': False},
            {'name': 'Abdominal Guard', 'category': 'Protective Gear', 'price': 349.00, 'stock': 30, 'featured': False},
            
            # Clothing
            {'name': 'Cricket Jersey', 'category': 'Clothing', 'price': 999.00, 'stock': 40, 'featured': True},
            {'name': 'Cricket Trousers', 'category': 'Clothing', 'price': 899.00, 'stock': 35, 'featured': False},
            {'name': 'Team Cricket Kit', 'category': 'Clothing', 'price': 2499.00, 'stock': 25, 'featured': True},
            
            # Footwear
            {'name': 'Cricket Spikes', 'category': 'Footwear', 'price': 3499.00, 'stock': 20, 'featured': True},
            {'name': 'Cricket Shoes', 'category': 'Footwear', 'price': 1999.00, 'stock': 25, 'featured': False},
            
            # Accessories
            {'name': 'Cricket Kit Bag', 'category': 'Accessories', 'price': 1899.00, 'stock': 30, 'featured': True},
            {'name': 'Bat Grip', 'category': 'Accessories', 'price': 199.00, 'stock': 100, 'featured': False},
            {'name': 'Stumps Set', 'category': 'Accessories', 'price': 899.00, 'stock': 20, 'featured': False},
        ]

        created_products = 0
        for prod_data in products_data:
            category = Category.objects.get(name=prod_data['category'])
            
            product, created = Product.objects.get_or_create(
                name=prod_data['name'],
                defaults={
                    'slug': slugify(prod_data['name']),
                    'category': category,
                    'price': prod_data['price'],
                    'stock': prod_data['stock'],
                    'featured': prod_data['featured'],
                    'description': f'High-quality {prod_data["name"].lower()} for cricket players. Made with premium materials for durability and performance.',
                    'available': True
                }
            )
            
            if created:
                created_products += 1
                self.stdout.write(self.style.SUCCESS(f'Created product: {product.name}'))
            else:
                self.stdout.write(self.style.WARNING(f'Product already exists: {product.name}'))

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created {len(created_categories)} categories and {created_products} products'
            )
        )
