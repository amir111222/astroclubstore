from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from account.models import User
from catalog.forms import ProductForm
from catalog.models import Category, InventoryMovement, Product, ProductVariant
from storefront.widgets import RichTextWidget
from commerce.models import CancellationRequest, Order
from payments.models import PaymentTransaction, RefundRecord
from storefront.models import SETTINGS_CONTENT_PAGES, ContentPage, HeroBanner, HomeSection
from astrostore.settings import StoreManifestStaticFilesStorage
from storefront.manager_views import PRICE_BOARD_PAGE_SIZE


class ManagerPermissionTests(TestCase):
    def test_staff_without_explicit_permission_cannot_manage_products(self):
        staff = User.objects.create_user(phone_number="09121234567", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(reverse("storefront:manager_products")).status_code, 403)

    def test_superuser_can_render_manager_dashboard_and_content_tools(self):
        owner = User.objects.create_superuser(phone_number="09121234567", password="safe-test-password")
        self.client.force_login(owner)
        self.assertEqual(self.client.get(reverse("storefront:manager_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("storefront:manager_banners")).status_code, 200)
        self.assertEqual(self.client.get(reverse("storefront:manager_product_create")).status_code, 200)


class HomeSectionImageTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser(phone_number="09120000000", password="safe-test-password")
        self.client.force_login(self.owner)

    def test_section_form_accepts_image_instead_of_letter_mark(self):
        response = self.client.get(reverse("storefront:manager_section_create"))
        self.assertContains(response, "تصویر بخش")
        self.assertNotContains(response, "category-symbol")
        png = SimpleUploadedFile(
            "section.png",
            b"\x89PNG\r\n\x1a\n" + bytes(range(16)),
            content_type="image/png",
        )
        response = self.client.post(reverse("storefront:manager_section_create"), {
            "title": "ویژه هفته",
            "kind": HomeSection.Kind.FEATURED,
            "position": 1,
            "is_visible": "on",
            "image": png,
        })
        self.assertEqual(response.status_code, 302)
        section = HomeSection.objects.get(title="ویژه هفته")
        self.assertTrue(section.image)


class HomeBannerSliderTests(TestCase):
    def _png(self, name):
        return SimpleUploadedFile(
            name,
            b"\x89PNG\r\n\x1a\n" + bytes(range(16)),
            content_type="image/png",
        )

    def test_home_uses_image_links_and_digikala_style_nav(self):
        HeroBanner.objects.create(title="اول", image=self._png("a.png"), cta_url="/products/item1/", is_active=True, position=0)
        HeroBanner.objects.create(title="دوم", image=self._png("b.png"), cta_url="https://example.com/sale", is_active=True, position=1)
        response = self.client.get(reverse("storefront:home"))
        self.assertContains(response, "data-banner-slider")
        self.assertContains(response, 'class="hero-slide-link"')
        self.assertContains(response, 'href="/products/item1/"')
        self.assertContains(response, 'target="_blank"')
        self.assertContains(response, 'rel="noopener noreferrer"')
        self.assertContains(response, "data-banner-next")
        self.assertContains(response, "data-banner-prev")
        self.assertContains(response, "data-banner-dot")
        self.assertNotContains(response, "انتخابی برای شما")
        self.assertNotContains(response, "hero-banner-image")

    def test_banner_form_is_image_and_link_only(self):
        owner = User.objects.create_superuser(phone_number="09120000001", password="safe-test-password")
        self.client.force_login(owner)
        response = self.client.get(reverse("storefront:manager_banner_create"))
        self.assertContains(response, "پیوند بنر")
        self.assertContains(response, "تصویر بنر")
        self.assertNotContains(response, "متن دکمه")
        self.assertNotContains(response, 'id="id_description"')
        self.assertNotContains(response, 'id="id_cta_text"')


class ProductPriceBoardTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser(phone_number="09120001111", password="safe-test-password")
        self.client.force_login(self.owner)
        self.mugs = Category.objects.create(name="ماگ", slug="mug")
        self.books = Category.objects.create(name="کتاب", slug="book")
        self.mug = Product.objects.create(
            name="ماگ رصد", slug="mug-1", sku="MUG-1", category=self.mugs,
            price_toman=120000, sale_price_toman=90000, status=Product.Status.PUBLISHED,
        )
        self.book = Product.objects.create(
            name="کتاب آسمان", slug="book-1", sku="BOOK-1", category=self.books,
            price_toman=200000, status=Product.Status.PUBLISHED,
        )

    def test_price_board_lists_search_and_category_filter(self):
        response = self.client.get(reverse("storefront:manager_product_prices"))
        self.assertContains(response, "ماگ رصد")
        self.assertContains(response, "کتاب آسمان")
        self.assertContains(response, 'name="price_toman"')
        self.assertContains(response, ">ویژه<")
        response = self.client.get(reverse("storefront:manager_product_prices"), {"q": "ماگ"})
        self.assertContains(response, "ماگ رصد")
        self.assertNotContains(response, "کتاب آسمان")
        response = self.client.get(reverse("storefront:manager_product_prices"), {"category": str(self.books.pk)})
        self.assertContains(response, "کتاب آسمان")
        self.assertNotContains(response, "ماگ رصد")

    def test_load_more_appends_next_rows(self):
        for i in range(PRICE_BOARD_PAGE_SIZE):
            Product.objects.create(
                name=f"کالای {i}", slug=f"item-{i}", sku=f"SKU-{i}",
                price_toman=1000 + i, status=Product.Status.PUBLISHED,
            )
        first = self.client.get(reverse("storefront:manager_product_prices"))
        self.assertEqual(len(first.context["products"]), PRICE_BOARD_PAGE_SIZE)
        self.assertTrue(first.context["has_more"])
        more = self.client.get(reverse("storefront:manager_product_prices"), {"partial": "1", "offset": PRICE_BOARD_PAGE_SIZE})
        self.assertEqual(more.status_code, 200)
        self.assertContains(more, "ماگ رصد")
        self.assertNotContains(more, "<html")

    def test_price_update_and_sale_guard(self):
        url = reverse("storefront:manager_product_price_update", args=(self.mug.pk,))
        response = self.client.post(url, {"price_toman": "150000", "sale_price_toman": "110000"}, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(response.json()["ok"], True)
        self.mug.refresh_from_db()
        self.assertEqual(self.mug.price_toman, 150000)
        self.assertEqual(self.mug.sale_price_toman, 110000)
        bad = self.client.post(url, {"price_toman": "100000", "sale_price_toman": "100000"}, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(bad.status_code, 400)


class LegalPageSettingsTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser(phone_number="09121234567", password="safe-test-password")
        self.client.force_login(self.owner)

    def test_settings_lists_legal_page_editors(self):
        response = self.client.get(reverse("storefront:manager_settings"))
        self.assertEqual(response.status_code, 200)
        for slug, title in SETTINGS_CONTENT_PAGES:
            self.assertContains(response, title)
            self.assertContains(response, reverse("storefront:manager_legal_page", args=(slug,)))
            self.assertTrue(ContentPage.objects.filter(slug=slug).exists())
        self.assertContains(response, reverse("storefront:about"))

    def test_legal_page_save_appears_on_public_page(self):
        url = reverse("storefront:manager_legal_page", args=("shipping",))
        response = self.client.post(url, {
            "title": "ارسال و تحویل",
            "body": "سفارش‌ها معمولاً ظرف سه روز کاری ارسال می‌شوند.",
            "meta_description": "شرایط ارسال",
            "is_published": "on",
        })
        self.assertRedirects(response, reverse("storefront:manager_settings"))
        public = self.client.get(reverse("storefront:content_page", args=("shipping",)))
        self.assertContains(public, "ظرف سه روز کاری")

    def test_about_page_save_appears_on_public_about(self):
        url = reverse("storefront:manager_legal_page", args=("about",))
        response = self.client.post(url, {
            "title": "دربارهٔ فروشگاه",
            "body": "این فروشگاه ابزار رصد آسمان می‌فروشد.",
            "meta_description": "درباره ما",
            "is_published": "on",
        })
        self.assertRedirects(response, reverse("storefront:manager_settings"))
        public = self.client.get(reverse("storefront:about"))
        self.assertContains(public, "ابزار رصد آسمان")

    def test_unknown_legal_slug_is_not_found(self):
        self.assertEqual(self.client.get(reverse("storefront:manager_legal_page", args=("not-a-page",))).status_code, 404)

    def test_legal_page_editor_loads_tinymce(self):
        response = self.client.get(reverse("storefront:manager_legal_page", args=("shipping",)))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "tinymce.min.js")
        self.assertContains(response, "js/editor.js")

    def test_legal_page_html_is_sanitized_on_public_page(self):
        url = reverse("storefront:manager_legal_page", args=("shipping",))
        response = self.client.post(url, {
            "title": "ارسال و تحویل",
            "body": '<p>سفارش‌ها معمولاً ظرف سه روز کاری ارسال می‌شوند.</p><script>alert(1)</script>',
            "meta_description": "شرایط ارسال",
            "is_published": "on",
        })
        self.assertRedirects(response, reverse("storefront:manager_settings"))
        page = ContentPage.objects.get(slug="shipping")
        self.assertIn("<p>", page.body)
        self.assertNotIn("<script>", page.body)
        public = self.client.get(reverse("storefront:content_page", args=("shipping",)))
        self.assertContains(public, "ظرف سه روز کاری")
        self.assertNotContains(public, "<script>")


class ManagerRichTextEditorTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser(phone_number="09121234567", password="safe-test-password")
        self.client.force_login(self.owner)

    def test_product_form_uses_shared_rich_text_widget(self):
        self.assertIsInstance(ProductForm().fields["description"].widget, RichTextWidget)

    def test_product_create_page_loads_editor(self):
        response = self.client.get(reverse("storefront:manager_product_create"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-rich-editor")
        self.assertContains(response, reverse("storefront:manager_editor_image"))

    def test_editor_image_upload_saves_valid_png(self):
        png = SimpleUploadedFile(
            "editor.png",
            b"\x89PNG\r\n\x1a\n" + bytes(range(16)),
            content_type="image/png",
        )
        response = self.client.post(reverse("storefront:manager_editor_image"), {"file": png})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("location", payload)
        self.assertIn("/media/editor/", payload["location"])

    def test_editor_image_upload_rejects_disguised_file(self):
        fake = SimpleUploadedFile("fake.png", b"not-an-image", content_type="image/png")
        response = self.client.post(reverse("storefront:manager_editor_image"), {"file": fake})
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json())

    def test_tinymce_vendor_paths_stay_in_static_manifest(self):
        storage = StoreManifestStaticFilesStorage()
        self.assertEqual(storage.hashed_name("vendor/tinymce/tinymce.min.js"), "vendor/tinymce/tinymce.min.js")
        self.assertEqual(storage.hashed_name("vendor/tinymce/plugins/image/plugin.min.js"), "vendor/tinymce/plugins/image/plugin.min.js")

    def test_staff_without_content_permission_cannot_upload_editor_image(self):
        staff = User.objects.create_user(phone_number="09129876543", is_staff=True)
        self.client.force_login(staff)
        png = SimpleUploadedFile(
            "editor.png",
            b"\x89PNG\r\n\x1a\n" + bytes(range(16)),
            content_type="image/png",
        )
        response = self.client.post(reverse("storefront:manager_editor_image"), {"file": png})
        self.assertEqual(response.status_code, 403)


class ManagerRefundWorkflowTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create_superuser(phone_number="09121234567", password="safe-test-password")
        self.customer = User.objects.create_user(phone_number="09129876543")
        self.client.force_login(self.manager)
        self.order = Order.objects.create(
            order_number="AS-REFUND-1", user=self.customer, total_toman=1000,
            status=Order.Status.CANCEL_REQUESTED, stock_reserved=True,
        )
        self.payment = PaymentTransaction.objects.create(
            order=self.order, amount_toman=1000, amount_rial=10000,
            status=PaymentTransaction.Status.PAID, reference_id="PAY-REF-1",
        )
        self.cancellation = CancellationRequest.objects.create(
            order=self.order, user=self.customer, previous_order_status=Order.Status.PROCESSING,
        )

    def test_cancellation_refund_only_reserves_remaining_amount_and_is_idempotent(self):
        RefundRecord.objects.create(
            payment=self.payment, amount_toman=300, reason="partial complete",
            status=RefundRecord.Status.CONFIRMED, requested_by=self.manager,
        )
        RefundRecord.objects.create(
            payment=self.payment, amount_toman=200, reason="pending",
            status=RefundRecord.Status.SUBMITTED, requested_by=self.manager,
        )
        url = reverse("storefront:manager_cancellation_resolution", args=(self.order.order_number,))

        self.client.post(url, {"action": "approve"})
        self.cancellation.refresh_from_db()
        self.assertEqual(self.cancellation.status, CancellationRequest.Status.APPROVED)
        refunds = list(self.payment.refunds.order_by("amount_toman").values_list("amount_toman", flat=True))
        self.assertEqual(refunds, [200, 300, 500])

        self.client.post(url, {"action": "approve"})
        self.assertEqual(self.payment.refunds.count(), 3)

    def test_refund_request_accepts_only_confirmed_review_receipts(self):
        self.payment.status = PaymentTransaction.Status.REVIEW
        self.payment.provider_code = "100"
        self.payment.reference_id = "CONFIRMED-REF"
        self.payment.save(update_fields=("status", "provider_code", "reference_id"))
        url = reverse("storefront:manager_refund_request", args=(self.order.order_number,))

        self.client.post(url, {"amount_toman": 300, "reason": "customer request"})
        self.assertEqual(self.payment.refunds.count(), 1)

        self.payment.provider_code = "0"
        self.payment.save(update_fields=("provider_code",))
        self.client.post(url, {"amount_toman": 300, "reason": "unverified receipt"})
        self.assertEqual(self.payment.refunds.count(), 1)

    def test_order_detail_shows_refund_form_for_verified_review_payment(self):
        self.payment.status = PaymentTransaction.Status.REVIEW
        self.payment.provider_code = "100"
        self.payment.reference_id = "CONFIRMED-REF"
        self.payment.save(update_fields=("status", "provider_code", "reference_id"))

        response = self.client.get(reverse("storefront:manager_order_detail", args=(self.order.order_number,)))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="amount_toman"')

    def test_refund_reconcile_rejects_terminal_and_overpayment_transitions(self):
        failed = RefundRecord.objects.create(
            payment=self.payment, amount_toman=100, reason="failed",
            status=RefundRecord.Status.FAILED, requested_by=self.manager,
        )
        url = reverse("storefront:manager_refund_reconcile", args=(failed.pk,))
        self.client.post(url, {"status": RefundRecord.Status.CONFIRMED, "external_reference": "RF-1"})
        failed.refresh_from_db()
        self.assertEqual(failed.status, RefundRecord.Status.FAILED)

        RefundRecord.objects.create(
            payment=self.payment, amount_toman=600, reason="already returned",
            status=RefundRecord.Status.CONFIRMED, requested_by=self.manager,
        )
        pending = RefundRecord.objects.create(
            payment=self.payment, amount_toman=500, reason="excess",
            requested_by=self.manager,
        )
        url = reverse("storefront:manager_refund_reconcile", args=(pending.pk,))
        self.client.post(url, {"status": RefundRecord.Status.CONFIRMED, "external_reference": "RF-2"})
        pending.refresh_from_db()
        self.assertEqual(pending.status, RefundRecord.Status.REQUESTED)


class InventoryBoardTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser(phone_number="09120002222", password="safe-test-password")
        self.client.force_login(self.owner)
        self.mug = Product.objects.create(
            name="ماگ رصد", slug="inv-mug", sku="INV-MUG",
            price_toman=50000, stock_quantity=4, status=Product.Status.PUBLISHED,
        )
        self.ebook = Product.objects.create(
            name="کتاب دیجیتال", slug="inv-ebook", sku="INV-EBOOK",
            price_toman=20000, product_type=Product.ProductType.DIGITAL,
            status=Product.Status.PUBLISHED,
        )

    def test_inventory_page_lists_physical_stock_stepper(self):
        response = self.client.get(reverse("storefront:manager_inventory"))
        self.assertContains(response, "ماگ رصد")
        self.assertContains(response, "INV-MUG")
        self.assertContains(response, "<table", html=False)
        self.assertContains(response, "موجودی فعلی")
        self.assertContains(response, "کد محصول")
        self.assertContains(response, "به‌روزرسانی")
        self.assertContains(response, "data-inventory-form")
        self.assertContains(response, "data-inventory-inc")
        self.assertContains(response, "data-inventory-dec")
        self.assertNotContains(response, 'name="delta"')
        self.assertNotContains(response, "کتاب دیجیتال")
        self.assertNotContains(response, "ثبت تغییر")

    def test_apply_button_sets_stock_from_quantity(self):
        url = reverse("storefront:manager_inventory")
        set_qty = self.client.post(url, {"product": str(self.mug.pk), "quantity": "۷"}, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(set_qty.json()["ok"], True)
        self.assertEqual(set_qty.json()["stock"], 7)
        self.mug.refresh_from_db()
        self.assertEqual(self.mug.stock_quantity, 7)
        self.assertEqual(InventoryMovement.objects.filter(product=self.mug, reason=InventoryMovement.Reason.ADJUSTMENT).count(), 1)

    def test_variant_row_adjusts_variant_stock(self):
        shirt = Product.objects.create(
            name="تیشرت", slug="inv-shirt", sku="INV-SHIRT",
            price_toman=80000, stock_quantity=0, status=Product.Status.PUBLISHED,
        )
        large = ProductVariant.objects.create(product=shirt, title="بزرگ", sku="INV-SHIRT-L", stock_quantity=2)
        url = reverse("storefront:manager_inventory")
        response = self.client.get(url)
        self.assertContains(response, "تیشرت — بزرگ")
        posted = self.client.post(
            url, {"product": str(shirt.pk), "variant": str(large.pk), "quantity": "3"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(posted.json()["stock"], 3)
        large.refresh_from_db()
        self.assertEqual(large.stock_quantity, 3)
