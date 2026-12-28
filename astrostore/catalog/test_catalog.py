from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from commerce.models import CartItem
from catalog.forms import ProductForm
from catalog.models import Category, Product
from catalog.validators import validate_image_upload


class CatalogTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name="کتاب نمونه", slug="کتاب-نمونه", sku="BOOK-1",
            price_toman=150000, stock_quantity=4, status=Product.Status.PUBLISHED,
        )

    def test_product_page_has_qty_stepper_and_gallery_hooks(self):
        response = self.client.get(reverse("catalog:product", kwargs={"slug": self.product.slug}))
        self.assertContains(response, "card-qty-control")
        self.assertContains(response, "data-qty-inc")
        self.assertContains(response, 'name="quantity"')
        self.assertContains(response, "data-product-gallery")

    def test_persian_slug_product_page_and_cart_routes_work(self):
        response = self.client.get(reverse("catalog:product", kwargs={"slug": self.product.slug}))
        self.assertEqual(response.status_code, 200)
        response = self.client.post(reverse("commerce:cart_add", kwargs={"slug": self.product.slug}), {"quantity": "1"})
        self.assertRedirects(response, reverse("commerce:cart"))
        self.assertEqual(CartItem.objects.count(), 1)

    def test_product_form_does_not_allow_inventory_bypass(self):
        self.assertNotIn("stock_quantity", ProductForm().fields)

    def test_rejects_disguised_non_image_upload(self):
        upload = SimpleUploadedFile("fake.png", b"not-an-image", content_type="image/png")
        with self.assertRaises(ValidationError):
            validate_image_upload(upload)

    def test_listing_filters_by_category_query_and_product_type(self):
        mugs = Category.objects.create(name="ماگ", slug="mugs")
        mug = Product.objects.create(
            name="ماگ زحل", slug="mug-zohal", sku="MUG-1", category=mugs,
            price_toman=200000, stock_quantity=3, status=Product.Status.PUBLISHED,
        )
        digital = Product.objects.create(
            name="کتاب دیجیتال", slug="ebook", sku="EBOOK-1",
            price_toman=50000, status=Product.Status.PUBLISHED,
            product_type=Product.ProductType.DIGITAL,
        )
        response = self.client.get(reverse("catalog:products"), {"category": "mugs"})
        self.assertContains(response, mug.name)
        self.assertNotContains(response, digital.name)
        self.assertContains(response, 'id="filter-type"')
        self.assertContains(response, "<select", html=False)
        response = self.client.get(reverse("catalog:products"), {"type": "digital"})
        self.assertContains(response, digital.name)
        self.assertNotContains(response, mug.name)
        self.assertNotContains(response, self.product.name)

    def test_listing_accepts_persian_price_range(self):
        cheap = Product.objects.create(
            name="ارزان", slug="cheap", sku="CHEAP-1",
            price_toman=10000, stock_quantity=2, status=Product.Status.PUBLISHED,
        )
        response = self.client.get(reverse("catalog:products"), {"max_price": "۲۰۰۰۰"})
        self.assertContains(response, cheap.name)
        self.assertNotContains(response, self.product.name)

    def test_listing_filter_drawer_has_toggle(self):
        response = self.client.get(reverse("catalog:products"))
        self.assertContains(response, "data-filter-toggle")
        self.assertContains(response, 'id="listing-filters"')

    def test_search_listing_renders_empty_state(self):
        self.product.status = Product.Status.DRAFT
        self.product.save(update_fields=("status",))
        response = self.client.get(reverse("catalog:products"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "محصولی پیدا نشد")
