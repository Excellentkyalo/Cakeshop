# store/management/commands/check_stock.py
from django.core.management.base import BaseCommand
from store.models import Product
from django.core.mail import send_mail

class Command(BaseCommand):
    help = 'Check low stock products and send alerts'
    
    def handle(self, *args, **kwargs):
        low_stock = Product.objects.filter(stock_status='low_stock')
        out_of_stock = Product.objects.filter(stock_status='out_of_stock')
        
        if low_stock or out_of_stock:
            message = "Low Stock Alert:\n\n"
            for product in low_stock:
                message += f"- {product.name}: {product.stock_quantity} units\n"
            
            message += "\nOut of Stock:\n"
            for product in out_of_stock:
                message += f"- {product.name}: 0 units\n"
            
            send_mail(
                'Stock Alert - Sweet Whisk',
                message,
                'noreply@sweetwhisk.com',
                ['admin@sweetwhisk.com'],
                fail_silently=False,
            )
            
            self.stdout.write(self.style.SUCCESS('Stock alert sent successfully'))
        else:
            self.stdout.write(self.style.SUCCESS('All products well stocked'))