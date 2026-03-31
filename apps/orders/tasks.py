import logging
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def send_order_confirmation_email(self, order_id):
    """
    Send order confirmation email to the customer.
    Retries up to 3 times if it fails.
    """
    try:
        from .models import Order
        order = Order.objects.select_related(
            "user"
        ).prefetch_related(
            "items__product"
        ).get(id=order_id)

        items_text = "\n".join([
            f"- {item.product.name} x{item.quantity} "
            f"@ ₹{item.price_at_purchase}"
            for item in order.items.all()
        ])

        message = f"""
            Hi {order.user.first_name or order.user.username},

            Your order #{order.id} has been confirmed!

            Items:
            {items_text}

            Total: ₹{order.total_amount}
            Shipping to: {order.shipping_address}

            Thank you for shopping with Storeback!
        """

        send_mail(
            subject=f"Order #{order.id} Confirmed — Storeback",
            message=message,
            from_email="orders@storeback.com",
            recipient_list=[order.user.email],
            fail_silently=False,
        )

        logger.info(
            f"Order confirmation email sent for order {order_id}"
        )
        return f"Email sent for order {order_id}"

    except Exception as exc:
        logger.error(
            f"Failed to send email for order {order_id}: {exc}"
        )
        # Retry after 60 seconds
        raise self.retry(exc=exc, countdown=60)


@shared_task
def send_low_stock_alert(product_id):
    """
    Alert the admin when a product's stock drops below 5.
    """
    try:
        from apps.products.models import Product
        product = Product.objects.get(id=product_id)

        send_mail(
            subject=f"Low Stock Alert — {product.name}",
            message=(
                f"Product '{product.name}' has only "
                f"{product.stock} units left in stock.\n\n"
                f"Please restock soon."
            ),
            from_email="alerts@storeback.com",
            recipient_list=["admin@storeback.com"],
            fail_silently=True,
        )

        logger.info(
            f"Low stock alert sent for product {product_id}"
        )

    except Exception as exc:
        logger.error(
            f"Failed to send low stock alert: {exc}"
        )


@shared_task
def send_order_status_update_email(order_id, new_status):
    """
    Notify customer when their order status changes.
    """
    try:
        from .models import Order
        order = Order.objects.select_related("user").get(
            id=order_id
        )

        status_messages = {
            "confirmed": "Your order has been confirmed and is being prepared.",
            "shipped": "Great news! Your order is on its way.",
            "delivered": "Your order has been delivered. Enjoy!",
            "cancelled": "Your order has been cancelled. Refund will be processed shortly.",
        }

        message = status_messages.get(
            new_status,
            f"Your order status has been updated to: {new_status}"
        )

        send_mail(
            subject=f"Order #{order.id} Update — Storeback",
            message=f"Hi {order.user.first_name or order.user.username},\n\n{message}",
            from_email="orders@storeback.com",
            recipient_list=[order.user.email],
            fail_silently=False,
        )

        logger.info(
            f"Status update email sent for order {order_id}"
        )

    except Exception as exc:
        logger.error(
            f"Failed to send status update for order {order_id}: {exc}"
        )